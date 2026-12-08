import json
from pathlib import Path

import pytest
import yaml
from test_cli_bundle import paths
from test_scenario import bundle

from resilience_engine.cli import main
from resilience_engine.contract_inputs import structurally_validate
from resilience_engine.report import build_report, render_text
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


@pytest.mark.parametrize("provider", ["azure", "aws"])
def test_conditional_report_and_canonical_inputs(provider: str, tmp_path: Path,
                                                 capsys: pytest.CaptureFixture[str]) -> None:
    docs = bundle(provider)
    arch = docs[2]["spec"]
    arch["evidence"].append({"id": "marginal", "provenance": "declared", "description": "synthetic"})
    gateway = next(c for c in arch["components"] if c["id"] == "gateway")
    gateway.update(probability="0.9998999999999", measurement_basis="time",
                   window_seconds=2592000, evidence=["marginal"])
    binding = next(b for b in arch["bindings"] if b["capability"] == "order")
    binding["required"] = {"ref": "gateway"}
    report = build_report(*docs)
    item = next(o for o in report["result"]["objective_results"] if o["objective"] == "order-availability")
    assert item["outcome"] == "indeterminate"
    assert "9998999999999/10000000000000 (display 0.999900000000)" in item["explanation"]
    assert "Conditional comparison: not_satisfied_under_model" in item["explanation"]
    assert item["evidence"] == ["marginal"]
    assert "probability" not in item and "bounds" not in item
    assert item["explanation"] in render_text(report)
    validate_report(report, docs[0], docs[1], docs[3], json.loads((FIXTURES / "patterns.json").read_text()))
    arch["components"].reverse()
    docs[1]["spec"]["objectives"].reverse()
    filenames = []
    for i, doc in enumerate(docs):
        path = tmp_path / f"{i}.yaml"
        path.write_text(yaml.safe_dump(doc))
        filenames.append(str(path))
    assert main(["evaluate", *filenames, "--format", "json"]) == 0
    assert json.loads(capsys.readouterr().out) == report


def test_comparison_alignment_and_boundaries(capsys: pytest.CaptureFixture[str]) -> None:
    assert main(["compare", *paths("azure"), *paths("aws"), "--format", "json"]) == 0
    result = json.loads(capsys.readouterr().out)
    row = next(o for o in result["objectives"] if o["objective"] == "order-availability")
    assert row["comparable_definition"]
    assert len(row["candidates"]) == 2
    assert all(e["business_outcome"] == "indeterminate" for e in row["candidates"])
    assert all("conditional_status" in e for e in row["candidates"])
    assert main(["compare", *paths("azure"), *paths("aws")[:-1]]) == 4
    assert main(["compare", *paths("azure"), *paths("azure")]) == 4
    assert main(["compare", *paths("azure"), *paths("aws")[:-1], paths("aws")[0]]) == 4
    assert not capsys.readouterr().out
