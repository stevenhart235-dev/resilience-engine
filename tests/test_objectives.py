from fractions import Fraction

import pytest
from test_scenario import bundle

from resilience_engine.objectives import (
    FAIL,
    SAT,
    UNKNOWN,
    compare_probability,
    error_budget,
    evaluate_objectives,
    evaluate_recovery_sequence,
)
from resilience_engine.probability import Result
from resilience_engine.report import build_report, render_text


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
    report = build_report(*docs)
    items = {item["objective"]: item for item in report["result"]["objective_results"]}
    assert items["order-rto"]["outcome"] == expected
    assert items["order-rpo"]["outcome"] == SAT
    assert f"Recovery observation: {seconds}s; {kind}" in items["order-rto"]["explanation"]
    assert "test-duration" in items["order-rto"]["evidence"]
    assert items["order-rto"]["explanation"] in render_text(report)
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


@pytest.mark.parametrize("provider", ["azure", "aws"])
def test_sequence_is_not_verified_recovery(provider: str) -> None:
    docs = bundle(provider)
    docs[3]["spec"]["recovery_steps"] = [
        {"id": key, "seconds": seconds, "duration_kind": kind,
         "restoration": restoration, "evidence": []}
        for key, seconds, kind, restoration in [
            ("detect", 60, "estimate", "infrastructure"),
            ("decide", 30, "estimate", "infrastructure"),
            ("restore", 240, "typical", "application"),
            ("route", 60, "upper-bound", "application"),
            ("verify", 90, "measured", "business")]]
    sequence = evaluate_recovery_sequence(*docs)
    assert sequence.elapsed_seconds == 480
    assert sequence.duration_kind == "mixed"
    assert [s[0] for s in sequence.steps] == ["detect", "decide", "restore", "route", "verify"]
    assert not sequence.business_verified
    report = build_report(*docs)
    assert "Declared recovery plan: 480s; mixed; not verified RTO" in report["result"]["findings"]
    items = {item["objective"]: item for item in report["result"]["objective_results"]}
    assert items["order-rto"]["outcome"] == UNKNOWN
    assert items["order-rpo"]["outcome"] == UNKNOWN
    assert evaluate_objectives(*docs)["order-rto"].status == UNKNOWN
    docs[3]["spec"]["recovery_steps"].reverse()
    assert evaluate_recovery_sequence(*docs).steps == tuple(reversed(sequence.steps))


@pytest.mark.parametrize("provider", ["azure", "aws"])
@pytest.mark.parametrize("probability,conditional", [("0.9", FAIL), ("1", SAT)])
def test_component_probability_not_business_outcome(provider: str, probability: str, conditional: str) -> None:
    docs = bundle(provider)
    arch = docs[2]["spec"]
    arch["evidence"].append({"id": "marginal", "provenance": "declared", "description": "synthetic"})
    gateway = next(c for c in arch["components"] if c["id"] == "gateway")
    gateway.update(probability=probability, measurement_basis="time",
                   window_seconds=2592000, evidence=["marginal"])
    binding = next(b for b in arch["bindings"] if b["capability"] == "order")
    binding["required"] = {"ref": "gateway"}
    result = evaluate_objectives(*docs)["order-availability"]
    assert result.status == UNKNOWN
    assert result.conditional_status == conditional
    assert result.evidence == ("marginal",)
    assert not result.business_verified
