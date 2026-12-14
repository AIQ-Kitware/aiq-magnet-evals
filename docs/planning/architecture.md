# Architecture

`aiq-magnet-evals` obtains one evaluation and publishes a bundle that readers
can open without the native engine. MAGNET and kwdagger schedule evaluations.
MAGNET selects which results to use as claim evidence. The
[architecture decisions](../adrs/README.md) record the constraints behind
this division of work.

## From request to bundle

```mermaid
flowchart TD
    plan["MAGNET and kwdagger compile a command from declared inputs"]
    direct["CLI or Python caller"]
    resolve["Resolve the evaluation in its native environment"]
    acquire["Reuse a stored result, execute, or import"]
    bundle["Return a run bundle"]
    evidence["MAGNET selects evidence for a claim"]
    plan -->|Job starts| resolve
    direct --> resolve
    resolve --> acquire --> bundle
    bundle -->|MAGNET readout| evidence
```

1. **Plan.** A scheduler can construct the whole command from declared
   inputs. Native resolution, serving lookups, and store access happen when
   the command runs. On resume, the scheduler checks for the declared output
   file. An explicit refresh can submit another acquisition for inputs that
   changed without a declared revision. [ADR-0013](../adrs/0013-offline-command-planning.md)
2. **Resolve.** An `EvaluationRequest` describes the measurement. Static
   validation checks it without importing the engine or task code. Native
   resolution produces a `ResolvedEvaluation` with the engine's interpreted
   configuration and the measurement identity. An `ExecutionContext` supplies
   operational inputs such as the worker interpreter, credentials, endpoint
   addresses, and output location.
3. **Acquire.** Plain `ensure` looks for a validated execution under
   `runs/`, keyed by measurement identity. With `import_source`, it looks
   under `imports/`, keyed by measurement and native content. On a miss
   it executes the engine or snapshots and normalizes the requested source.
   The snapshot must match the content identified for the import.
   The store rechecks reusable entries under their acquisition lock and
   promotes only a successful, reusable attempt to the corresponding slot.
   [ADR-0011](../adrs/0011-single-flight-and-content-keyed-imports.md) ·
   [ADR-0012](../adrs/0012-imports-are-not-executions.md)
4. **Publish and read.** Publication stages a bundle and renames it into a new
   destination. Every published attempt has `ATTEMPT_TERMINAL`. A succeeded
   attempt also has `RUN_COMPLETE`. `results.json` holds normalized records,
   and the manifest inventories retained native files with checksums. Readers
   can verify the bundle and read metrics without starting the engine.
   A succeeded bundle can report partial coverage. MAGNET applies its own
   evidence policy to the status and coverage.
   [Bundle layout](../api.md#run-bundle-manifest-schema-1) ·
   [ADR-0004](../adrs/0004-run-artifacts-and-status.md)

`run` and `import-native` write standalone bundles at a caller-supplied
destination. They use the same runtime and publication code as `ensure`.
The [API reference](../api.md) lists the commands, contracts, and store paths.

## Identities

| Identity | What it identifies |
| --- | --- |
| Scheduler node | Declared work and output in MAGNET and kwdagger. |
| Measurement | The resolved engine, adapter, task, data, model, and settings that determine what is computed. Unknown provenance disables reuse for that identity. |
| Native artifacts | The paths and bytes of retained native files. An import uses this identity to select the requested content. |
| Normalized artifact | The measurement, native artifact digest, adapter version, schema version, and normalized result together. |
| MAGNET evidence view | A bundle together with MAGNET's metric selection, coverage policy, and projection. |

The package keeps its own normalized result schema based on native fixture
comparisons. Native files preserve detail beyond the normalized view.
[ADR-0003](../adrs/0003-identity-model.md) · [ADR-0008](../adrs/0008-normalized-schema-fixture-decision.md)

## Code map

| Area | Where to start |
| --- | --- |
| Requests, contexts, and results | [contracts.py](../../magnet_evals/contracts.py) |
| User commands and dispatch | [cli/](../../magnet_evals/cli/) |
| Reuse, acquisition locks, and promotion | [ensure.py](../../magnet_evals/ensure.py), [store.py](../../magnet_evals/store.py) |
| Native resolution, execution, import, and cancellation | [runner.py](../../magnet_evals/runner.py), [worker.py](../../magnet_evals/worker.py) |
| Engine selection and adapter contract | [registry.py](../../magnet_evals/backends/registry.py), [base.py](../../magnet_evals/backends/base.py) |
| Measurement identity | [identity.py](../../magnet_evals/identity.py) |
| Bundle publication and engine-free readout | [artifacts.py](../../magnet_evals/artifacts.py), [outputs.py](../../magnet_evals/outputs.py) |

The runner uses the selected interpreter for isolated resolution, execution,
and import. It exposes the caller's `magnet_evals` and `kwconf` packages
through a private path. Native dependencies and task plugins must be
importable in the worker environment. Engines with blocking execution can
require an owned worker even when the caller supplies no separate interpreter.
[Worker setup](../api.md#python-api-import-magnet_evals) · [ADR-0005](../adrs/0005-backend-contract-and-workers.md)

For an adapter change, start with the backend protocol and the relevant
[adapter package](../../magnet_evals/backends/). Use the
[engine-free schema tests](../../tests/test_schema_compat.py) and the
[native conformance suite](../../tests/native/test_conformance.py) to check
the normalized bundle and engine behavior. The [release checks](../release-gate.md)
show how to run the pinned native environments.
