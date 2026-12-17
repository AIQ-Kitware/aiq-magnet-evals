# aiq-magnet-evals

Run evaluations with Inspect, OLMo Eval, HELM, or Harbor and read the resulting
metrics and artifacts through one interface. Given a request and a result
store, `ensure` resolves the measurement, reuses a matching validated result
when available, and otherwise executes it and saves the run.

The [technical overview](presentations/aiq-magnet-evals/README.md) follows an
example benchmark from a MAGNET recipe through execution and result readout.

## Quickstart

From the checkout, create an engine-free CLI environment and a separate
Inspect worker. The example uses a deterministic local provider and needs no
GPU, Docker, or API key.

```bash
python3.11 -m venv .venv-evals
.venv-evals/bin/python -m pip install .
python3.11 -m venv .venv-inspect
.venv-inspect/bin/python -m pip install \
    -c dev/environments/phase1/inspect-py311-constraints.txt 'inspect-ai==0.3.272'
```

Activate the CLI environment to run `aiq-magnet-evals`. You can also invoke
the same commands with `python -m magnet_evals`.

Use a fresh store for the walkthrough. The first `ensure` reports
`"action": "executed"`. The second reports `"action": "reused"` and returns
the same bundle path.

```bash
source .venv-evals/bin/activate
request=examples/inspect_generation_request.json
store=$(mktemp -d)

aiq-magnet-evals validate "$request"
aiq-magnet-evals ensure "$request" --store "$store" --worker-python .venv-inspect/bin/python
aiq-magnet-evals ensure "$request" --store "$store" --worker-python .venv-inspect/bin/python > "$store/reuse.json"

bundle=$(python -c 'import json, sys; print(json.load(sys.stdin)["path"])' < "$store/reuse.json")
aiq-magnet-evals show "$bundle"
```

The same CLI environment can read metrics from the saved bundle.

```bash
python - "$bundle" <<'PY'
import sys

from magnet_evals import load_run
from magnet_evals.outputs import select_metrics

run = load_run(sys.argv[1])
for metric in select_metrics(run, metric="accuracy"):
    print(metric.metric, metric.value)
PY
```

## Choose an operation

| Command | Use it to |
| --- | --- |
| `validate REQUEST` | Check request structure and adapter options without loading a native engine. |
| `ensure REQUEST --store DIR` | Obtain a stored result. Add `--import-source SOURCE` to acquire an import keyed by that native content. |
| `run REQUEST --output DIR` | Execute once and write a standalone bundle. |
| `resolve REQUEST` | Inspect the native configuration and measurement identity, including why reuse may be unavailable. |
| `import-native REQUEST SOURCE --output DIR` | Normalize existing native artifacts into a standalone bundle. |
| `show RUN_DIR` | Read a saved bundle, including metrics and failure diagnostics, without the native engine. |

Native resolution, execution, and import can use `--worker-python PYTHON` to
select an engine environment. Requests describe the measurement. Supply
credentials through the environment or the Python API's `ExecutionContext.env`.
See the [API reference](docs/api.md) for request fields, worker setup, result
status, and store layout.

Inspect users can also submit a serialized single-task Inspect call.

```json
{
  "inspect_config": {
    "tasks": "python:magnet_evals.examples.inspect_tasks:generation",
    "model": "aiq_example/local",
    "registration_modules": ["magnet_evals.examples.inspect_tasks"]
  },
  "data_revision": "example-v1",
  "models": [
    {"role": "primary", "provider": "aiq_example", "model": "local", "revision": "local-v1"}
  ]
}
```

Use this request with the same `validate`, `ensure`, and `show` sequence.
`models` supplies identity information for the same native model and is
optional when the request declares its model and roles entirely in
`inspect_config`. The evaluator translates this input to the existing
request shape. Matching effective legacy requests can reuse its results.
The native form accepts Inspect task and model arguments and evaluation
options as serializable keys. Run-owned settings such as log directories
and callbacks remain controlled by the evaluator.

## Examples and engine support

The JSON requests live in the checkout's [examples directory](examples/).
`inspect_ai_request.json` and `olmo_eval_request.json` are templates that need
a task and model. The runnable Inspect and OLMo examples use tasks and providers
in the installed package. The `inspect_external_endpoint` and `olmo_agent`
examples also need the local endpoint supplied by
`python -m magnet_evals.examples.chat_server`. See [the walkthrough](dev/walkthrough.sh)
for the endpoint and worker setup.

The Inspect Docker sandbox example and Harbor synthetic example need a usable
Docker daemon. Run the Harbor example from the checkout root so its
`path:tests/native/harbor_tasks` input resolves. It uses an oracle and needs no
model or GPU.

The [native capability matrix](docs/planning/phase1-capabilities.md) records
tested combinations for Inspect `0.3.272`, OLMo Eval
`73ade80e24f796af55caeb8fd7b75a7f3fd607fd` (isolated worker checkout), and
HELM `0.5.14`. [Harbor evidence](docs/planning/harbor-evidence.md) covers
the experimental `0.23.0` adapter in an isolated Python 3.12+ worker.
[SWE-bench protocols](docs/swebench.md) documents Verified and Pro V2,
including the scope of the recorded acceptance runs.

## MAGNET

MAGNET's `magnet.backends.magnet_evals.EvaluationNode` schedules work and selects
claim evidence. This package obtains the evaluation and preserves its
artifacts. The [integration plan](docs/planning/aiq-magnet-integration-plan.md)
and [integration evidence](docs/planning/integration-evidence.md) describe how
they work together.

## Development

```bash
python -m pip install -e '.[tests]'
python -m pytest -q
```

- [Architecture overview](docs/planning/architecture.md) traces a request through
  the worker, store, and bundle reader and shows where each part lives.
- [Architecture decisions](docs/adrs/README.md) record the design constraints.
- [Release checks](docs/release-gate.md) describe native test environments and CI.
- [Planning](docs/planning/README.md) tracks implementation and evidence.
- [Security review](docs/security-review.md) describes the trust model.

Use `aiq-magnet-evals phase1-probe` to inspect the local environment. The
probe accepts `--checkout ENGINE=PATH` for one or more native source
checkouts. The [validation ledger](docs/planning/phase1-evidence.md) records
the completed Phase 1 checklist.
