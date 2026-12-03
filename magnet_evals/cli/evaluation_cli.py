"""Commands for requests, evaluation runs, and saved bundles."""

from __future__ import annotations

import asyncio
import json
from pathlib import Path
from typing import Any, Sequence

import kwconf

from magnet_evals.cli._config import _cli_args
from magnet_evals.contracts import EvaluationRequest, ExecutionContext
from magnet_evals.ensure import ensure_evaluation
from magnet_evals.errors import RequestValidationError
from magnet_evals.outputs import load_run
from magnet_evals.runner import (
    import_evaluation,
    resolve_evaluation,
    resolve_evaluation_async,
    run_evaluation,
    validate_request,
)
from magnet_evals.store import ResultStore


def _load_request(path: Path) -> EvaluationRequest:
    try:
        data = json.loads(path.read_text())
    except (OSError, ValueError) as ex:
        raise RequestValidationError(f"cannot read request {path}: {ex}") from ex
    if not isinstance(data, dict):
        raise RequestValidationError(f"request must be a JSON object: {path}")
    try:
        return EvaluationRequest.from_dict(data)
    except (KeyError, TypeError, ValueError) as ex:
        raise RequestValidationError(f"invalid request {path}: {ex}") from ex


def _validate(path: Path) -> int:
    request = _load_request(path)
    validate_request(request)
    print(json.dumps({"valid": True, "engine": request.engine}, sort_keys=True))
    return 0


class ValidateCLI(kwconf.Config):
    """Statically validate a request without importing the native engine."""

    request: str | Path = kwconf.Value(
        position=1, required=True, parser=str, help="Request JSON file."
    )

    @classmethod
    def main(cls, argv: Sequence[str] | str | bool | None = True, **kwargs: Any) -> int:
        return _validate(Path(_cli_args(cls, argv, kwargs).request))


def _resolve(path: Path, output: Path | None, worker_python: str | None = None) -> int:
    request = _load_request(path)
    if worker_python:
        context = ExecutionContext(output_dir=Path.cwd(), worker_python=worker_python)
        resolved = asyncio.run(resolve_evaluation_async(request, context))
    else:
        resolved = resolve_evaluation(request)
    text = json.dumps(resolved.to_dict(), indent=2, sort_keys=True) + "\n"
    if output:
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text(text)
        print(output)
    else:
        print(text, end="")
    return 0


class ResolveCLI(kwconf.Config):
    """Resolve a request in the native engine environment and print its identity."""

    request: str | Path = kwconf.Value(
        position=1, required=True, parser=str, help="Request JSON file."
    )
    output: str | Path | None = kwconf.Value(
        None, parser=str, help="Write the resolved request here."
    )
    worker_python: str | None = kwconf.Value(
        None, parser=str, help="Resolve inside this engine interpreter."
    )

    @classmethod
    def main(cls, argv: Sequence[str] | str | bool | None = True, **kwargs: Any) -> int:
        args = _cli_args(cls, argv, kwargs)
        output = None if args.output is None else Path(args.output)
        return _resolve(Path(args.request), output, args.worker_python)


def _ensure(args: EnsureCLI) -> int:
    outcome = ensure_evaluation(
        _load_request(Path(args.request)),
        args.store,
        worker_python=args.worker_python,
        timeout_seconds=args.timeout,
        import_source=args.import_source,
        allow_external_symlinks=args.allow_external_symlinks,
    )
    payload = {
        "action": outcome.action,
        "path": str(outcome.run.path),
        "status": outcome.run.result.status,
        "measurement_identity": outcome.resolved.identity.to_dict(),
        "reuse_reason": outcome.reuse_reason,
        "import_identity": outcome.import_identity,
        "waited": outcome.waited,
    }
    print(json.dumps(payload, indent=2, sort_keys=True))
    return 0 if outcome.run.result.status == "succeeded" else 2


class EnsureCLI(kwconf.Config):
    """Reuse a validated stored result, or import/execute and publish one."""

    request: str | Path = kwconf.Value(
        position=1, required=True, parser=str, help="Request JSON file."
    )
    store: str | Path | ResultStore = kwconf.Value(
        required=True, parser=str, help="Result store directory."
    )
    worker_python: str | None = kwconf.Value(
        None, parser=str, help="Engine worker interpreter."
    )
    timeout: float | None = kwconf.Value(
        None, type=float, help="Execution timeout in seconds."
    )
    import_source: str | Path | None = kwconf.Value(
        None, parser=str, help="Import these native artifacts instead of executing."
    )
    allow_external_symlinks: bool = kwconf.Value(
        False,
        isflag=True,
        help="Follow symlinks leaving the import source (trusted sources only).",
    )

    @classmethod
    def main(cls, argv: Sequence[str] | str | bool | None = True, **kwargs: Any) -> int:
        return _ensure(_cli_args(cls, argv, kwargs))


def _run(args: RunCLI) -> int:
    request = _load_request(Path(args.request))
    context = ExecutionContext(
        output_dir=Path(args.output),
        worker_python=args.worker_python,
        timeout_seconds=args.timeout,
    )
    bundle = run_evaluation(request, context)
    print(bundle.path)
    return 0 if bundle.result.status == "succeeded" else 2


class RunCLI(kwconf.Config):
    """Execute a request and atomically publish a run bundle."""

    request: str | Path = kwconf.Value(
        position=1, required=True, parser=str, help="Request JSON file."
    )
    output: str | Path = kwconf.Value(
        required=True, parser=str, help="Run bundle directory to publish."
    )
    worker_python: str | None = kwconf.Value(
        None, parser=str, help="Engine worker interpreter."
    )
    timeout: float | None = kwconf.Value(
        None, type=float, help="Execution timeout in seconds."
    )

    @classmethod
    def main(cls, argv: Sequence[str] | str | bool | None = True, **kwargs: Any) -> int:
        return _run(_cli_args(cls, argv, kwargs))


def _import_native(args: ImportNativeCLI) -> int:
    request = _load_request(Path(args.request))
    context = ExecutionContext(
        output_dir=Path(args.output), worker_python=args.worker_python
    )
    bundle = import_evaluation(
        request,
        args.source,
        context,
        allow_external_symlinks=args.allow_external_symlinks,
    )
    print(bundle.path)
    return 0 if bundle.result.status == "succeeded" else 2


class ImportNativeCLI(kwconf.Config):
    """Import native engine artifacts into an engine-free run bundle."""

    request: str | Path = kwconf.Value(
        position=1, required=True, parser=str, help="Request JSON file."
    )
    source: str | Path = kwconf.Value(
        position=2, required=True, parser=str, help="Native artifacts to import."
    )
    output: str | Path = kwconf.Value(
        required=True, parser=str, help="Run bundle directory to publish."
    )
    worker_python: str | None = kwconf.Value(
        None,
        parser=str,
        help="Resolve and read native artifacts in this engine interpreter.",
    )
    allow_external_symlinks: bool = kwconf.Value(
        False,
        isflag=True,
        help="Follow symlinks leaving the import source (trusted sources only).",
    )

    @classmethod
    def main(cls, argv: Sequence[str] | str | bool | None = True, **kwargs: Any) -> int:
        return _import_native(_cli_args(cls, argv, kwargs))


def _show(args: ShowCLI) -> int:
    bundle = load_run(args.run_dir, verify_checksums=not args.no_verify)
    payload = {
        "path": str(bundle.path),
        "complete": bundle.complete,
        "engine": bundle.result.engine,
        "status": bundle.result.status,
        "measurement_identity": bundle.resolved.identity.to_dict(),
        "records": [record.to_dict() for record in bundle.result.records],
        "sample_count": len(bundle.result.samples),
        "diagnostics": dict(bundle.result.diagnostics),
        "manifest": dict(bundle.manifest),
    }
    print(json.dumps(payload, indent=2, sort_keys=True))
    return 0


class ShowCLI(kwconf.Config):
    """Inspect a published run without engine dependencies."""

    run_dir: str | Path = kwconf.Value(
        position=1, required=True, parser=str, help="Run bundle directory."
    )
    no_verify: bool = kwconf.Value(
        False, isflag=True, help="Skip checksum verification."
    )

    @classmethod
    def main(cls, argv: Sequence[str] | str | bool | None = True, **kwargs: Any) -> int:
        return _show(_cli_args(cls, argv, kwargs))
