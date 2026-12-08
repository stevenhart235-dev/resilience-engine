import json
from pathlib import Path

import pytest
import yaml
from test_cli_bundle import paths
from test_scenario import bundle

from resilience_engine.cli import main
from resilience_engine.comparison import compare_bundles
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


@pytest.mark.parametrize("provider", ["azure", "aws"])
def test_report_bounds_assumptions_and_refusal(provider: str) -> None:
    docs = bundle(provider)
    arch = docs[2]["spec"]
    arch["evidence"].extend([
        {"id": "marginal", "provenance": "declared", "description": "Synthetic marginals"},
        {"id": "ind-proof", "provenance": "assumed", "description": "Synthetic independence"},
    ])
    arch["components"].extend([
        {"id": key, "kind": "application", "domains": [], "probability": "0.9999999999999",
         "measurement_basis": "time", "window_seconds": 2592000, "evidence": ["marginal"]}
        for key in ("test-a", "test-b")
    ])
    arch["assumptions"] = []
    binding = next(b for b in arch["bindings"] if b["capability"] == "order")
    binding["required"] = {"all_of": [{"ref": "test-a"}, {"ref": "test-b"}]}

    def item():
        report = build_report(*docs)
        structurally_validate(report)
        validate_report(report, docs[0], docs[1], docs[3],
                        json.loads((FIXTURES / "patterns.json").read_text()))
        result = next(o for o in report["result"]["objective_results"] if o["objective"] == "order-availability")
        assert result["outcome"] == "indeterminate"
        assert "probability" not in result and "bounds" not in result
        assert result["explanation"] in render_text(report)
        return result

    bounded = item()
    assert "4999999999999/5000000000000 (display 0.999999999999)" in bounded["explanation"]
    assert "9999999999999/10000000000000 (display 1.000000000000)" in bounded["explanation"]
    assert bounded["evidence"] == ["marginal"]
    arch["assumptions"] = [{"id": "test-ind", "kind": "mutual-independence",
                            "components": ["test-a", "test-b"], "rationale": "Synthetic test",
                            "evidence": ["ind-proof"]}]
    exact = item()
    assert "99999999999980000000000001/100000000000000000000000000" in exact["explanation"]
    assert "Independence assumptions used: test-ind" in exact["explanation"]
    assert exact["evidence"] == ["ind-proof", "marginal"]
    binding["required"] = {"any_of": [{"ref": "test-a"}, {"ref": "test-b"}]}
    refused = item()
    assert refused["method_status"] == "unsupported"
    assert "capacity and switching" in refused["explanation"]


def test_incompatible_comparison_and_isolation() -> None:
    azure = bundle("azure")
    aws = bundle("aws")
    baseline = build_report(*azure)
    objective = next(o for o in aws[1]["spec"]["objectives"] if o["id"] == "order-availability")
    objective["target_probability"] = "0.95"
    comparison = compare_bundles([list(azure), list(aws)])
    row = next(o for o in comparison["objectives"] if o["objective"] == "order-availability")
    assert not row["comparable_definition"]
    assert "incompatible" in row["uncertainty"]
    assert comparison["conclusion"].startswith("No preferred candidate")
    assert baseline in comparison["reports"]
    assert build_report(*azure) == baseline
    assert comparison == compare_bundles([list(aws), list(azure)])


@pytest.mark.parametrize("provider", ["azure", "aws"])
def test_prop12_no_volatile_execution_metadata(provider: str, capsys: pytest.CaptureFixture[str]) -> None:
    args = ["evaluate", *paths(provider), "--format", "json"]
    assert main(args) == 0
    first = capsys.readouterr().out.encode("utf-8")
    report = json.loads(first)
    assert "execution_metadata" not in report
    assert "execution_metadata" not in report["result"]
    for key in ("generated_at", "duration_ms"):
        assert key not in report and key not in report["result"]
    assert main(args) == 0
    assert capsys.readouterr().out.encode("utf-8") == first
    assert main(["evaluate", *paths(provider)]) == 0
    text = capsys.readouterr().out.encode("utf-8")
    assert main(["evaluate", *paths(provider)]) == 0
    assert capsys.readouterr().out.encode("utf-8") == text
