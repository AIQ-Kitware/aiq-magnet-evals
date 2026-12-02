"""Evaluator command-line entry point and command configurations."""

from magnet_evals._version import __version__ as __version__
from magnet_evals.cli._main import AiqMagnetEvalsCLI, main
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
from magnet_evals.cli.swebench_cli import ExportPredictionsCLI, SWEBenchCLI

__all__ = [
    'AiqMagnetEvalsCLI',
    'BackendsCLI',
    'EnginesCLI',
    'EnsureCLI',
    'ExportPredictionsCLI',
    'ImportNativeCLI',
    'Phase1ProbeCLI',
    'Phase1StatusCLI',
    'ResolveCLI',
    'RunCLI',
    'SWEBenchCLI',
    'ShowCLI',
    'ValidateCLI',
    '__version__',
    'main',
]
