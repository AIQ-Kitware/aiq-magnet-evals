"""SWE-bench commands for working with retained results."""

from __future__ import annotations

from pathlib import Path
from typing import Any, Sequence

import kwconf

from magnet_evals.cli._config import _cli_args


class ExportPredictionsCLI(kwconf.Config):
    """Export captured Inspect patches into official SWE-bench JSONL."""

    run_dir: str | Path = kwconf.Value(position=1, required=True, parser=str)
    output: str | Path = kwconf.Value(required=True, parser=str)

    @classmethod
    def main(cls, argv: Sequence[str] | str | bool | None = True, **kwargs: Any) -> int:
        from magnet_evals.benchmarks.swe_bench_verified import export_predictions

        args = _cli_args(cls, argv, kwargs)
        print(export_predictions(args.run_dir, args.output))
        return 0


class SWEBenchCLI(kwconf.ModalCLI):
    """SWE-bench benchmark protocols and retained patch tooling."""


SWEBenchCLI.register(ExportPredictionsCLI, command="export-predictions")
