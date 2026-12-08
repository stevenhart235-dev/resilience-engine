"""Supplementary context integration."""
import json
from fractions import Fraction
from pathlib import Path

import pytest
import yaml
from test_scenario import bundle

from resilience_engine.cli import main
from resilience_engine.contract_inputs import ContractInputError, structurally_validate
from resilience_engine.evaluation_context import branch_identities, expression_identity
from resilience_engine.objectives import evaluate_objectives
from resilience_engine.report import build_report, render_text
from resilience_engine.report_contract import validate_report


def parallel_fixture(provider: str, independent: bool):
    docs = bundle(provider)
    arch = docs[2]["spec"]
    arch["evidence"].append({"id": "synthetic", "provenance": "declared", "description": "Synthetic assertions"})
    arch["components"].extend([
        {"id": k, "kind": "application", "domains": [], "probability": "0.999",
         "measurement_basis": "time", "window_seconds": 2592000, "evidence": ["synthetic"]}
        for k in ("test-a", "test-b")])
    arch["assumptions"] = ([{"id": "test-ind", "kind": "mutual-independence",
                            "components": ["test-a", "test-b"], "rationale": "Synthetic independence",
                            "evidence": ["synthetic"]}] if independent else [])
    expr = {"any_of": [{"ref": "test-a"}, {"ref": "test-b"}]}
    next(b for b in arch["bindings"] if b["capability"] == "order")["required"] = expr
    context = {"schema_version": "1.0", "kind": "evaluation_context", "id": "test-context",
               "spec": {"architecture": docs[2]["id"], "occurrences": [], "alternatives": [
                   {"capability": "order", "expression": expression_identity(expr, {c["id"]: c for c in arch["components"]}), "basis": "time",
                    "window_seconds": 2592000, "population": None,
                    "branches": branch_identities(expr, {c["id"]: c for c in arch["components"]}),
                    "capacity": True, "switching": True, "evidence": ["synthetic"]}]}}
    return docs, context


@pytest.mark.parametrize("provider", ["azure", "aws"])
@pytest.mark.parametrize("independent", [True, False])
def test_parallel_context(provider: str, independent: bool) -> None:
    docs, context = parallel_fixture(provider, independent)
    result = evaluate_objectives(*docs, context)["order-availability"]
    assert result.status == "indeterminate"
    assert result.probability is not None
    if independent:
        assert result.probability.probability == Fraction("0.999999")
    else:
        assert result.probability.bounds == (Fraction("0.999"), Fraction(1))
    assert "synthetic" in result.evidence
    report = build_report(*docs, context=context)
    structurally_validate(report)
    patterns = json.loads((Path(__file__).parent / "fixtures" / "patterns.json").read_text())
    validate_report(report, docs[0], docs[1], docs[3], patterns)
    item = next(o for o in report["result"]["objective_results"] if o["objective"] == "order-availability")
    assert item["outcome"] == "indeterminate"
    assert "probability" not in item and "bounds" not in item
    assert "synthetic" in item["evidence"]
    assert item["explanation"] in render_text(report)
    if independent:
        assert "999999/1000000 (display 0.999999000000)" in item["explanation"]
        assert "Independence assumptions used: test-ind" in item["explanation"]
    else:
        assert "999/1000 (display 0.999000000000)" in item["explanation"]
        assert "1/1 (display 1.000000000000)" in item["explanation"]
    assert report["id"] != build_report(*docs)["id"]
    context["spec"]["alternatives"][0]["branches"].pop()
    with pytest.raises(ContractInputError):
        evaluate_objectives(*docs, context)


def test_occurrence_budget() -> None:
    docs = bundle("azure")
    obj = next(o for o in docs[1]["spec"]["objectives"] if o["id"] == "order-availability")
    obj.update(basis="occurrences", target_probability="0.999")
    docs[2]["spec"]["evidence"].append({"id": "synthetic", "provenance": "declared", "description": "Synthetic count"})
    context = {"schema_version": "1.0", "kind": "evaluation_context", "id": "test-context",
               "spec": {"architecture": docs[2]["id"], "alternatives": [], "occurrences": [
                   {"application": docs[0]["id"], "objective": obj["id"], "capability": obj["capability"],
                    "success_criteria": obj["success_criteria"], "window_seconds": obj["window_seconds"],
                    "population": "synthetic-orders", "count": 1000000, "evidence": ["synthetic"]}]}}
    result = evaluate_objectives(*docs, context)[obj["id"]]
    assert result.budget == 1000 and result.budget_unit == "occurrences"
    assert result.status == "indeterminate"
    assert evaluate_objectives(*docs)[obj["id"]].budget is None
    report = build_report(*docs, context=context)
    item = next(o for o in report["result"]["objective_results"] if o["objective"] == obj["id"])
    assert "Exact error budget: 1000 occurrences" in item["explanation"]
    assert "synthetic" in item["evidence"]
    context["spec"]["occurrences"][0]["evidence"] = ["missing"]
    with pytest.raises(ContractInputError):
        evaluate_objectives(*docs, context)


def test_resolved_scope_and_shared_dependency() -> None:
    values = []
    for provider in ("azure", "aws"):
        docs, context = parallel_fixture(provider, True)
        arch = docs[2]["spec"]
        components = {c["id"]: c for c in arch["components"]}
        expr = next(b for b in arch["bindings"] if b["capability"] == "order")["required"]
        entry = context["spec"]["alternatives"][0]
        components["gateway"]["configuration"] = {"audit": "unrelated"}
        assert expression_identity(expr, components) == entry["expression"]
        expr["any_of"].reverse()
        assert expression_identity(expr, components) == entry["expression"]
        shared = dict(components["test-a"], id="test-db", probability="0.9995")
        arch["components"].append(shared)
        components["test-db"] = shared
        for key in ("test-a", "test-b"):
            components[key]["requires"] = {"ref": "test-db"}
        with pytest.raises(ContractInputError, match="expression mismatch"):
            evaluate_objectives(*docs, context)
        entry["expression"] = expression_identity(expr, components)
        entry["branches"] = branch_identities(expr, components)
        arch["assumptions"][0]["components"].append("test-db")
        result = evaluate_objectives(*docs, context)["order-availability"]
        assert result.probability is not None
        assert result.probability.probability == Fraction(1998998001, 2000000000)
        assert result.status == "indeterminate"
        values.append(result.probability.probability)
        entry["switching"] = False
        with pytest.raises(ContractInputError):
            evaluate_objectives(*docs, context)
    assert values[0] == values[1]


def test_context_cli(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    groups = []
    contexts = []
    for provider in ("azure", "aws"):
        docs, context = parallel_fixture(provider, True)
        paths = []
        for i, doc in enumerate(docs):
            path = tmp_path / f"{provider}-{i}.json"
            path.write_text(json.dumps(doc))
            paths.append(str(path))
        path = tmp_path / f"{provider}-context.json"
        path.write_text(json.dumps(context))
        contexts.append(str(path))
        groups.extend(paths)
        assert main(["validate", *paths, str(path)]) == 0
        capsys.readouterr()
        assert main(["evaluate", *paths, str(path), "--format", "json"]) == 0
        output = capsys.readouterr().out
        yaml_path = path.with_suffix(".yaml")
        yaml_path.write_text(yaml.safe_dump(context))
        assert main(["evaluate", *reversed(paths), str(yaml_path), "--format", "json"]) == 0
        assert capsys.readouterr().out == output
    assert main(["compare", *groups, *contexts, "--format", "json"]) == 0
    comparison = json.loads(capsys.readouterr().out)
    row = next(o for o in comparison["objectives"] if o["objective"] == "order-availability")
    assert all(e["business_outcome"] == "indeterminate" for e in row["candidates"])
    assert main(["compare", *groups, contexts[0], "--format", "json"]) == 0
    isolated = json.loads(capsys.readouterr().out)
    row = next(o for o in isolated["objectives"] if o["objective"] == "order-availability")
    assert sum(e["method_status"] == "unsupported" for e in row["candidates"]) == 1
    assert main(["compare", *groups, contexts[0], contexts[0]]) == 4
