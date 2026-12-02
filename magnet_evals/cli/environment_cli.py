"""Commands for discovering engines and inspecting local environments."""
from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Sequence

import kwconf

from magnet_evals.backends.registry import registrations
from magnet_evals.cli._config import _cli_args
from magnet_evals.engines import ENGINE_SPECS
from magnet_evals.phase1 import PHASE1_TASKS
from magnet_evals.probes.api_surface import probe_all_api_surfaces
from magnet_evals.probes.environment import host_facts, probe_all_engine_imports
from magnet_evals.probes.model import ProbeReport
from magnet_evals.probes.source import inspect_checkout


def _phase1_status(as_json: bool) -> int:
    rows = [task.__dict__ for task in PHASE1_TASKS]
    if as_json:
        print(json.dumps(rows, indent=2, sort_keys=True))
    else:
        for task in PHASE1_TASKS:
            print(f'{task.id:6} {task.status:7} {task.title}')
            print(f'       {task.note}')
    return 0


class Phase1StatusCLI(kwconf.Config):
    """Show the refined phase-1 checklist."""

    emit_json: bool = kwconf.Value(False, isflag=True, alias=['json'], help='Emit JSON instead of text.')

    @classmethod
    def main(cls, argv: Sequence[str] | str | bool | None = True, **kwargs: Any) -> int:
        return _phase1_status(_cli_args(cls, argv, kwargs).emit_json)


def _parse_checkouts(values: list[str]) -> dict[str, str]:
    parsed: dict[str, str] = {}
    for item in values:
        if '=' not in item:
            raise SystemExit(f'--checkout expects ENGINE=PATH, got {item!r}')
        engine, path = item.split('=', 1)
        if engine not in ENGINE_SPECS:
            known = ', '.join(sorted(ENGINE_SPECS))
            raise SystemExit(f'unknown engine {engine!r}; expected one of: {known}')
        parsed[engine] = path
    return parsed


def _phase1_probe(args: Phase1ProbeCLI) -> int:
    records = probe_all_engine_imports()
    records.extend(probe_all_api_surfaces())
    for engine, path in _parse_checkouts(list(args.checkout or [])).items():
        records.extend(inspect_checkout(engine, path))
    report = ProbeReport(
        schema_version=1,
        generated_at=datetime.now(timezone.utc).isoformat(),
        host=host_facts(),
        records=records,
    )
    if args.output:
        path = report.write_json(Path(args.output))
        print(path)
    else:
        print(json.dumps(report.to_dict(), indent=2, sort_keys=True))
    return 0


class Phase1ProbeCLI(kwconf.Config):
    """Capture local package/source facts without executing native evaluations."""

    checkout: Sequence[str] | None = kwconf.Value(
        [], nargs='*', parser=str,
        help='Upstream checkouts to inspect, as ENGINE=PATH (several may follow one --checkout).',
    )
    output: str | Path | None = kwconf.Value(None, parser=str, help='Write a JSON probe report here.')

    @classmethod
    def main(cls, argv: Sequence[str] | str | bool | None = True, **kwargs: Any) -> int:
        return _phase1_probe(_cli_args(cls, argv, kwargs))


def _engines(as_json: bool) -> int:
    rows = {key: spec.__dict__ for key, spec in ENGINE_SPECS.items()}
    if as_json:
        print(json.dumps(rows, indent=2, sort_keys=True))
    else:
        for key in sorted(ENGINE_SPECS):
            spec = ENGINE_SPECS[key]
            print(f'{key}: {spec.repository}')
            print(f'  pin_state={spec.pin_state} candidate_revision={spec.candidate_revision!r}')
            print(f'  candidate_version={spec.candidate_version!r}')
            print(f'  python_hint={spec.python_requirement_hint!r}')
    return 0


class EnginesCLI(kwconf.Config):
    """Show phase-1 engine research metadata."""

    emit_json: bool = kwconf.Value(False, isflag=True, alias=['json'], help='Emit JSON instead of text.')

    @classmethod
    def main(cls, argv: Sequence[str] | str | bool | None = True, **kwargs: Any) -> int:
        return _engines(_cli_args(cls, argv, kwargs).emit_json)


def _backends(as_json: bool) -> int:
    rows = {key: registration.__dict__ for key, registration in registrations().items()}
    if as_json:
        print(json.dumps(rows, indent=2, sort_keys=True))
    else:
        for key, row in sorted(rows.items()):
            print(f'{key}: {row["module"]}:{row["factory"]} experimental={row["experimental"]}')
    return 0


class BackendsCLI(kwconf.Config):
    """Show implemented lazy backend adapters."""

    emit_json: bool = kwconf.Value(False, isflag=True, alias=['json'], help='Emit JSON instead of text.')

    @classmethod
    def main(cls, argv: Sequence[str] | str | bool | None = True, **kwargs: Any) -> int:
        return _backends(_cli_args(cls, argv, kwargs).emit_json)
