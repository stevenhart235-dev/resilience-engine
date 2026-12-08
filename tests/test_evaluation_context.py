"""Supplementary context integration."""
from fractions import Fraction

import pytest
from test_scenario import bundle

from resilience_engine.contract_inputs import ContractInputError
from resilience_engine.evaluation_context import branch_identities, expression_identity
from resilience_engine.objectives import evaluate_objectives
from resilience_engine.report import build_report


@pytest.mark.parametrize("provider", ["azure", "aws"])
@pytest.mark.parametrize("independent", [True, False])
def test_parallel_context(provider: str, independent: bool) -> None:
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
                   {"capability": "order", "expression": expression_identity(expr), "basis": "time",
                    "window_seconds": 2592000, "population": None,
                    "branches": branch_identities(expr, {c["id"]: c for c in arch["components"]}),
                    "capacity": True, "switching": True, "evidence": ["synthetic"]}]}}
    result = evaluate_objectives(*docs, context)["order-availability"]
    assert result.status == "indeterminate"
    assert result.probability is not None
    if independent:
        assert result.probability.probability == Fraction("0.999999")
    else:
        assert result.probability.bounds == (Fraction("0.999"), Fraction(1))
    assert "synthetic" in result.evidence
    assert build_report(*docs, context=context)["id"] != build_report(*docs)["id"]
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
    context["spec"]["occurrences"][0]["evidence"] = ["missing"]
    with pytest.raises(ContractInputError):
        evaluate_objectives(*docs, context)
