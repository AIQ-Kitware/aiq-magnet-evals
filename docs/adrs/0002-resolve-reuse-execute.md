# ADR-0002: Resolve, reuse/import, or execute

Status: Accepted. [ADR-0011](0011-single-flight-and-content-keyed-imports.md)
adds single-flight reuse, [ADR-0012](0012-imports-are-not-executions.md)
specifies explicit imports, and [ADR-0013](0013-offline-command-planning.md)
places this operation at job execution time.

## Context

A useful evaluation abstraction must do more than index already-computed scores.
Callers need one operation that can satisfy a fully specified evaluation from a
valid existing result when possible and execute the native engine when needed.

## Decision

The conceptual central operation is:

```text
request for execution or explicit native import
  -> statically validate
  -> resolve native meaning
  -> compute reusable measurement identity, or record why identity is unresolved
  -> check the store slot for the requested operation
  -> reuse a validated result or obtain it by executing or importing as requested
  -> normalize and atomically publish any new attempt
  -> return an engine-independent RunBundle
```

The convenience API for this operation is `ensure`.

Static validation must be side-effect free. It must not import arbitrary task
factories, start models, invoke tools, download datasets, or publish results.
Resolution that is required for reusable identity happens separately, in an
appropriate native worker when necessary.

If a mutable input cannot be resolved strongly enough to justify reuse, the
system must disable reuse instead of manufacturing a stable-looking identity.

## Consequences

`aiq-magnet-evals` is closer to a content-addressed build/runtime system for evaluations
than to a leaderboard database. Search/indexing of accumulated runs may be useful,
but it is secondary to reproducibly obtaining a requested evaluation.

A cache hit is accepted only after its manifest/artifacts validate against the
resolved measurement identity and terminal state.
