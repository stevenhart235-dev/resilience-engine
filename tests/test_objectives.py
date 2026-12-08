from fractions import Fraction

import pytest

from resilience_engine.objectives import (
    FAIL,
    SAT,
    UNKNOWN,
    compare_probability,
    error_budget,
    evaluate_objectives,
)
from resilience_engine.probability import Result
from test_scenario import bundle


def test_exact_threshold_and_budgets() -> None:
    assert error_budget(Fraction("0.9999"), 2592000) == Fraction("259.2")
    assert error_budget(Fraction("0.999"), 1000000) == 1000
    assert compare_probability(Result(Fraction("0.9998999999999"), None), Fraction("0.9999")) == FAIL
    assert compare_probability(Result(None, None, bounds=(Fraction("0.9"), Fraction(1))), Fraction("0.95")) == UNKNOWN


@pytest.mark.parametrize("provider", ["azure", "aws"])
@pytest.mark.parametrize("kind,seconds,verified,expected", [
    ("measured", 480, True, FAIL), ("measured", 120, True, SAT),
    ("measured", 120, False, UNKNOWN), ("typical", 120, True, UNKNOWN),
    ("estimate", 120, True, UNKNOWN), ("upper-bound", 120, True, SAT),
    ("upper-bound", 480, True, UNKNOWN)])
def test_scoped_recovery(provider: str, kind: str, seconds: int, verified: bool, expected: str) -> None:
    docs = bundle(provider)
    obs = docs[3]["spec"]["recovery_observations"][0]
    obs.update(duration_seconds=seconds, duration_kind=kind, business_verified=verified)
    obs["claims"] = []
    obs["evidence"] = []
    claims = [("duration", seconds, kind), ("data-loss", 0, "measured")]
    obs.update(data_loss_seconds=0, loss_kind="measured")
    if verified:
        claims.append(("business-success", True, "measured"))
    for metric, value, semantics in claims:
        identity = "test-" + metric
        docs[2]["spec"]["evidence"].append({
            "id": identity, "provenance": "measured" if semantics == "measured" else "documented",
            "source": "synthetic fixture", "description": "test observation",
            "recovery_claim": {"scenario": docs[3]["id"], "capability": obs["capability"],
                               "metric": metric, "value": value, "kind": semantics,
                               "data_scope": obs["data_scope"]}})
        obs["claims"].append(identity)
        obs["evidence"].append(identity)
    results = evaluate_objectives(*docs)
    assert results["order-rto"].status == expected
    assert results["order-rpo"].status == SAT
    assert results["order-rto"].business_verified == verified
    docs[1]["spec"]["objectives"][5]["data_scope"] = "different records"
    assert evaluate_objectives(*docs)["order-rpo"].status == UNKNOWN


@pytest.mark.parametrize("provider", ["azure", "aws"])
def test_unknown_fixture_and_occurrence_budget(provider: str) -> None:
    docs = bundle(provider)
    results = evaluate_objectives(*docs)
    assert results["order-rto"].status == UNKNOWN
    assert results["order-rpo"].status == UNKNOWN
    assert results["order-availability"].budget == Fraction("259.2")
    docs[1]["spec"]["objectives"][3]["basis"] = "occurrences"
    result = evaluate_objectives(*docs)["order-availability"]
    assert result.status == UNKNOWN and result.budget is None
