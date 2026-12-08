import json
from pathlib import Path

import pytest
from test_cli_bundle import paths

from resilience_engine.cli import main
from resilience_engine.contract_inputs import structurally_validate
from resilience_engine.report_contract import validate_report

FIXTURES = Path(__file__).parent / "fixtures"


@pytest.mark.parametrize("provider", ["azure", "aws"])
def test_evaluate_report(provider: str, capsys: pytest.CaptureFixture[str]) -> None:
    args = ["evaluate", *paths(provider), "--format", "json"]
    assert main(args) == 0
    first = capsys.readouterr().out
    report = json.loads(first)
    structurally_validate(report)
    app, objectives, _, scenario, _ = [json.loads(Path(p).read_text()) for p in paths(provider)]
    validate_report(report, app, objectives, scenario, json.loads((FIXTURES / "patterns.json").read_text()))
    assert main(args) == 0
    assert capsys.readouterr().out == first
    assert main(["evaluate", *reversed(paths(provider)), "--format", "json"]) == 0
    assert capsys.readouterr().out == first
    assert main(["evaluate", *paths(provider)]) == 0
    assert report["result"]["input_fingerprint"] in capsys.readouterr().out
    assert not report["result"]["recommendations"]
    assert any(o["outcome"] == "indeterminate" for o in report["result"]["objective_results"])


def test_compare_and_errors(capsys: pytest.CaptureFixture[str], tmp_path: Path) -> None:
    assert main(["compare", *paths("azure"), *paths("aws"), "--format", "json"]) == 0
    first = capsys.readouterr().out
    result = json.loads(first)
    assert len(result["reports"]) == 2
    assert main(["compare", *reversed(paths("aws")), *reversed(paths("azure")), "--format", "json"]) == 0
    assert capsys.readouterr().out == first
    assert main(["evaluate", *paths("azure")[:-1]]) == 4
    assert main(["evaluate", str(tmp_path / "missing.json")]) == 5
    bad = tmp_path / "bad.json"
    bad.write_text("{")
    assert main(["evaluate", str(bad)]) == 3
    assert not capsys.readouterr().out
