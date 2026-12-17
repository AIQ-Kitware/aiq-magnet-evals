# aiq-magnet-evals API, CLI, and contracts

Version 0.1.0 is the compatibility baseline for the public API and saved
bundles. Adapter modules (`magnet_evals.backends.*`) and the worker protocol
are internal. See the
[architecture overview](planning/architecture.md) for the request lifecycle
and the [capability matrix](planning/phase1-capabilities.md) for the tested
engine, task, and provider combinations.

## Python API (`import magnet_evals`)

| Name | Purpose |
| --- | --- |
| `EvaluationRequest`, `ModelBinding` | Measurement inputs: engine, task, revisions, model roles, task/generation/engine options. JSON-shaped; credential-bearing keys are rejected. |
| `ExecutionContext` | Operational inputs that never enter identity: `output_dir`, `env` (secrets), `worker_python`, `timeout_seconds`, `model_endpoints` (`{role: base_url}`, e.g. leased endpoints: Inspect accepts any role the request binds, OLMo Eval the primary role only, HELM none). |
| `validate_request(request)` | Static validation. Imports no engine and no task code. |
| `resolve_evaluation(request)` / `resolve_evaluation_async(request, context, *, require_secrets=True)` | Native resolution and measurement identity. The async form runs inside `context.worker_python` when one is given. `require_secrets=False` resolves before declared secrets exist (identity never needs their values); `ensure` always resolves that way, so reuse needs no credentials and only execution checks them. |
| `run_evaluation[_async](request_or_resolved, context)` | Execute once and atomically publish a run bundle at `context.output_dir`. The sync form refuses to run inside an active event loop. |
| `import_evaluation[_async](request_or_resolved, source, context, *, allow_external_symlinks=False, expected_native_identity=None)` | Normalize existing native artifacts into a bundle. The source is snapshotted once; normalization and the preserved native files come from that snapshot. Resolution and native reading run in `context.worker_python` when given. |
| `ensure_evaluation[_async](request, store, *, env, worker_python, timeout_seconds, import_source, allow_external_symlinks, model_endpoints, lock_held=False, expected_import_identity=None)` | Reuse a validated stored result, otherwise import or execute into a new attempt and promote a success. Single-flight per reusable identity (ADR-0011). With `import_source`, reuse only an import of the same native content; imports never become the canonical result (ADR-0012); `expected_import_identity` pins the content. Returns `EnsureOutcome(action, run, resolved, attempt, reuse_reason, import_identity, waited)`. `lock_held=True`: the caller already holds this acquisition's lock in another process (e.g. a scheduler gate deciding whether to lease an endpoint); `ensure` then skips taking it. |
| `native_source_identity(source, *, allow_external_symlinks=False)` | Engine-free content identity of native artifacts, equal to the `native_artifact_identity` their import publishes. |
| `ResultStore(root)` | Content-addressed store: `lookup`, `check_reuse`, `check_import_reuse`, `attempts(digest)`, `publish`, `promote`, `promote_import`, `acquisition_lock`. |
| `load_run(path)` | Engine-free bundle reader. `magnet_evals.outputs` also provides `select_metrics`, `sample_records`, `native_artifacts`, `trajectory_detail`, and related helpers. |
| `MeasurementIdentity`, `ResolvedEvaluation`, `EvaluationResult` | Result contracts. |
| `ENGINE_SPECS`, `EngineSpec` | Verified pins and engine notes. |

The worker environment supplies the engine. The caller supplies
`magnet_evals` and `kwconf` through a private directory on `PYTHONPATH`
(`magnet_evals.runner.worker_package_path`). Task, plugin, and registration
modules must therefore be importable in the worker environment itself: installed
there, on `PYTHONPATH`, or shipped inside `magnet_evals` (like
`magnet_evals.examples`).

Errors derive from `magnet_evals.errors.AiqEvalsError`. The main ones are
`RequestValidationError`, `MissingDependencyError`, `EngineCompatibilityError`,
`ExecutionError`, `ArtifactError`, and `ActiveEventLoopError`.

## CLI (`aiq-magnet-evals`, alias `aiq-evals`)

Built with kwconf (`aiq-magnet-evals <command> --help`). Options accept
`--name value`, `--name=value`, and dashed or underscored spellings.
`phase1-probe --checkout` takes several `ENGINE=PATH` values after one flag.

| Command | Purpose |
| --- | --- |
| `validate REQUEST` | Static validation |
| `resolve REQUEST [--worker-python PY] [--output F]` | Print the resolved request and its identity |
| `ensure REQUEST --store DIR [--worker-python PY] [--timeout S] [--import-source SRC] [--allow-external-symlinks]` | The central operation; prints the action, path, status, identity, reuse reason, import identity, and whether it waited for a concurrent acquisition |
| `run REQUEST --output DIR [--worker-python PY] [--timeout S]` | Execute once |
| `import-native REQUEST SOURCE --output DIR [--worker-python PY] [--allow-external-symlinks]` | Import native artifacts |
| `show RUN_DIR [--no-verify]` | Inspect a bundle without engines |
| `backends`, `engines`, `phase1-probe` | Introspection |
| `swebench export-predictions RUN_DIR --output FILE` | Export retained Inspect patches for the official SWE-bench grader |

Exit status is 0 on success. Expected request, engine, and artifact errors
print a message to stderr and return 1. `ensure`, `run`, and `import-native`
return 2 when the published result is not `succeeded`. Use `show` on the
bundle path to read its saved diagnostics.

## Request (schema 1)

```json
{"schema_version": 1, "engine": "helm|olmo_eval|inspect_ai|harbor", "task": "...",
 "task_revision": "...|null", "data_revision": "...|null",
 "models": [{"role": "primary", "model": "...", "provider": "...|null",
             "revision": "...|null", "cache_token": "...|null", "provider_options": {}}],
 "task_options": {}, "generation": {}, "engine_options": {"required_secrets": ["NAME"]}}
```

Secret values come from `ExecutionContext.env` or, for names declared in
`required_secrets`, the inherited environment. A direct run checks declared
secrets before native resolution or execution. `ensure` checks them when it
needs to execute. Reuse and native import can proceed without the values. Values
of 8 characters or more are scrubbed from worker logs and normalized results.

Identity is reusable only when the task is pinned (`task_revision` or a
hashed source), `data_revision` is set, every model has a `revision` or
`cache_token`, and the engine revision/version is known and verified. Otherwise
`unknown_reasons` explains why, and `ensure` creates a new attempt for the
requested execution or import.

- **HELM:** `task` is a run entry without `model=`; `task_options` accepts
  `max_eval_instances` and `num_train_trials`; `engine_options.plugins` takes
  module names.
- **OLMo Eval:** `harness_config`, `task_modules`, `upstream_revision`, and
  save flags.
- **Inspect:** `eval_options`, `registration_modules`, `log_format`, and
  `upstream_revision`. `provider_options.base_url` becomes `model_base_url`.
- **Harbor:** `task` is a `path:` reference to a local task collection.
  `task_options` accepts `task_ids`, `agent`, `n_attempts`, and `n_concurrent`.
  Set `task_options.endpoint_location` to `sandbox` for installed agents or
  `host` for agents whose model client runs in the worker. The
  [synthetic oracle request](../examples/harbor_synthetic_request.json) uses
  a checkout-relative task path and needs a Docker daemon.

### Native HELM requests

`EvaluationRequest.from_dict` and the CLI accept a single HELM CLI run entry
under `helm_config.run_entries`. Supply a concrete `model=` in the entry or a
primary model binding. Use `model_deployment=` to select a named deployment in
HELM's registry. Custom registry entries can come from a HELM registration
plugin listed in `helm_config.plugins`. The plugin runs in the HELM environment.

```json
{
  "task_revision": "helm-builtin",
  "data_revision": "helm-builtin",
  "models": [{"role": "primary", "model": "simple/model1", "revision": "local-v1"}],
  "helm_config": {
    "run_entries": ["simple_mcqa:model=simple/model1,model_deployment=simple/model1"],
    "max_eval_instances": 1
  }
}
```

The primary binding can add a revision or cache token. Conflicting declarations
fail validation. Use HELM run expanders for settings such as temperature and
the CLI-style options `max_eval_instances` and `num_train_trials` for run size.
HELM owns run expansion, default deployment selection and validation of the
model–deployment pair. Use separate requests for different models.

The canonical request and expanded `RunSpec` survive in `resolved_request.json`.
Its `resolved_facts.model_configuration` records public registry metadata and
effective adapter settings by run spec. The native and normalized run specs
record what HELM wrote during execution. Registry facts describe a configured
deployment. A caller-supplied revision remains a declaration. Registry client
arguments outside the public projection stay with the runtime registry.

### Native Inspect model settings

`inspect_config.model` and entries in `inspect_config.model_roles` accept a
`provider/model` string or a serialized Inspect model configuration. For example,
the following role settings pass separate model constructor arguments and
generation settings to Inspect.

```json
{
  "model_roles": {
    "grader": {
      "model": "openai/gpt-4o-mini",
      "args": {"responses_api": false},
      "config": {"temperature": 0.0, "max_tokens": 64}
    }
  }
}
```

The configuration belongs inside `inspect_config`. A common model binding can
provide the same role's revision and provider arguments. A setting supplied
through both forms must agree. `base_url` locates the role's endpoint and a
leased endpoint can override it at execution. Supply credentials through the
execution environment. Each role accepts one model.

Resolved worker settings are preserved alongside the request. Inspect's
evaluation logs, also available in the normalized record's `native_config`,
contain the model arguments and generation settings that Inspect reported.

## Run bundle (manifest schema 1)

```text
run_manifest.json   identity, reusable flag, native inventory + checksums (exact set),
                    native/normalized artifact identities, metadata_checksums for
                    resolved_request/results/attempt JSON, symlink notes
resolved_request.json
results.json        EvaluationResult (records, metrics, coverage, samples, diagnostics)
attempt.json        status, diagnostics, public execution context (env keys only);
                    canonical runs also carry source_attempt (path, identities)
ATTEMPT_TERMINAL    always; the terminal status
RUN_COMPLETE        only for succeeded
native/             retained native artifacts (authoritative)
```

Status (`succeeded`, `failed`, `cancelled`, `incomplete`) is separate from
coverage (`complete`, `partial`, `unknown`), as ADR-0004 requires.

## Result store layout

```text
runs/<dd>/<digest>/                    canonical successful runs (reusable)
imports/<dd>/<digest>/<native-id>/     successful imports, keyed by native content
attempts/<dd>/<digest>/<utc>-<rand>/   every terminal attempt
attempts/_unkeyed/<utc>-<rand>/        attempts with non-reusable identity
quarantine/<name>-<utc>-<rand>/        published runs that later failed validation
locks/<dd>/<key>.lock                  single-flight acquisition locks (flock)
```
