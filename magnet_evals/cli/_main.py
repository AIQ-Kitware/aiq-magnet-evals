"""Register and dispatch the public evaluator commands."""
from __future__ import annotations

import sys

import kwconf

from magnet_evals._version import __version__
from magnet_evals.cli.environment_cli import (
    BackendsCLI,
    EnginesCLI,
    Phase1ProbeCLI,
    Phase1StatusCLI,
)
from magnet_evals.cli.evaluation_cli import (
    EnsureCLI,
    ImportNativeCLI,
    ResolveCLI,
    RunCLI,
    ShowCLI,
    ValidateCLI,
)
from magnet_evals.cli.swebench_cli import SWEBenchCLI
from magnet_evals.errors import AiqEvalsError


class AiqMagnetEvalsCLI(kwconf.ModalCLI):
    """Backend-agnostic evaluation runtime and artifact tooling."""

    __prog__ = 'aiq-magnet-evals'
    __version__ = __version__


for _command, _cli in (
    ('phase1-status', Phase1StatusCLI),
    ('phase1-probe', Phase1ProbeCLI),
    ('engines', EnginesCLI),
    ('backends', BackendsCLI),
    ('validate', ValidateCLI),
    ('resolve', ResolveCLI),
    ('ensure', EnsureCLI),
    ('run', RunCLI),
    ('import-native', ImportNativeCLI),
    ('show', ShowCLI),
    ('swebench', SWEBenchCLI),
):
    AiqMagnetEvalsCLI.register(_cli, command=_command)


def main(argv: list[str] | None = None) -> int:
    """Console entry point (``aiq-magnet-evals``); returns the exit status."""
    try:
        return AiqMagnetEvalsCLI.main(argv=argv)
    except AiqEvalsError as ex:
        print(f'aiq-magnet-evals: {ex}', file=sys.stderr)
        return 1
