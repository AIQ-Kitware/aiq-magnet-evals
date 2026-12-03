import json
import warnings
from pathlib import Path

from magnet_evals.cli import Phase1ProbeCLI, ResolveCLI, main
from magnet_evals.worker import ExecuteCLI


def test_engines_json(capsys):
    assert main(["engines", "--json"]) == 0
    data = json.loads(capsys.readouterr().out)
    assert "olmo_eval" in data


def test_probe_json(capsys):
    assert main(["phase1-probe"]) == 0
    data = json.loads(capsys.readouterr().out)
    assert data["schema_version"] == 1
    assert len(data["records"]) >= 6


def test_resolve_reports_unknown_engine_on_stderr(tmp_path, capsys):
    request = tmp_path / "request.json"
    request.write_text(
        json.dumps(
            {
                "engine": "unregistered-engine",
                "task": "example",
                "models": [{"role": "primary", "model": "example"}],
            }
        )
    )

    assert main(["resolve", str(request)]) == 1
    out, err = capsys.readouterr()
    assert out == ""
    assert err.startswith(
        "aiq-magnet-evals: unknown evaluation engine 'unregistered-engine'"
    )
    assert "Traceback" not in err


def test_config_annotations_accept_programmatic_values(tmp_path: Path) -> None:
    request = tmp_path / "request.json"
    output = tmp_path / "resolved.json"
    checkouts = ("helm=source",)

    with warnings.catch_warnings():
        warnings.simplefilter("error", UserWarning)
        resolve = ResolveCLI.cli(
            argv=False, data={"request": request, "output": output}
        )
        probe = Phase1ProbeCLI.cli(argv=False, data={"checkout": checkouts})
        execute = ExecuteCLI.cli(
            argv=False,
            data={
                "resolved": output,
                "output_dir": tmp_path,
                "result": request,
            },
        )

    assert resolve.request == request and resolve.output == output
    assert probe.checkout == checkouts
    assert execute.resolved == output and execute.output_dir == tmp_path
