import json
from pathlib import Path

import pytest

from resilience_engine.boolean import Truth
from resilience_engine.contract_inputs import ContractInputError
from resilience_engine.scenario import evaluate_scenario

FIXTURES = Path(__file__).parent / "fixtures"


def bundle(provider: str) -> list:
    return [json.loads((FIXTURES / f"{name}.json").read_text()) for name in
            ("application", "objectives", f"{provider}-architecture",
             f"{provider}-scenario", f"{provider}-catalog")]


@pytest.mark.parametrize("provider", ["azure", "aws"])
def test_zone_exposure_and_shared_unknown(provider: str) -> None:
    docs = bundle(provider)
    result = evaluate_scenario(*docs)
    assert result.failed_domains == ("zone-a",)
    assert result.local_states["api-a"] is Truth.UNKNOWN
    assert result.local_states["api-b"] is Truth.TRUE
    assert result.dependency_states["api-b"] is Truth.UNKNOWN
    assert result.capabilities["browse"].state == "indeterminate"
    assert not result.capabilities["browse"].business_verified


@pytest.mark.parametrize("provider", ["azure", "aws"])
def test_region_descendants_and_explicit_failure(provider: str) -> None:
    docs = bundle(provider)
    spec = docs[3]["spec"]
    spec["failed_domains"] = ["region"]
    spec["failed_components"] = ["api-a", "api-b"]
    result = evaluate_scenario(*docs)
    assert {"region", "zone-a", "zone-b"} <= set(result.failed_domains)
    assert result.local_states["database"] is Truth.UNKNOWN
    assert result.local_states["api-a"] is Truth.FALSE
    assert result.capabilities["browse"].state == "unavailable"


def nominal() -> list:
    docs = bundle("azure")
    docs[3]["spec"].update(failed_domains=[], unknown_components=[], failed_components=[])
    # Synthetic generic dependency context for testing logical degradation only.
    for component in docs[2]["spec"]["components"]:
        component.pop("operation_dependencies", None)
    return docs


def test_degradation_and_snapshot_isolation() -> None:
    docs = nominal()
    first = evaluate_scenario(*docs)
    assert first.capabilities["browse"].state == "operational"
    docs[3]["spec"]["failed_components"] = ["recommendation-service"]
    second = evaluate_scenario(*docs)
    browse = second.capabilities["browse"]
    assert browse.state == "degraded"
    assert browse.declared_criteria == ("catalog-returned",)
    assert browse.declared_availability_success is True
    assert not browse.business_verified and not browse.capacity_verified and not browse.switching_verified
    assert second.capabilities["recommendations"].state == "unavailable"
    assert first.capabilities["browse"].state == "operational"
    docs[3]["spec"]["failed_components"] = ["storage"]
    assert evaluate_scenario(*docs).capabilities["browse"].state == "indeterminate"
    docs[3]["spec"].update(failed_components=[], unknown_components=["storage"])
    assert evaluate_scenario(*docs).capabilities["browse"].state == "indeterminate"


def test_surviving_alternative_is_not_business_success() -> None:
    docs = nominal()
    docs[3]["spec"]["failed_components"] = ["api-a"]
    browse = evaluate_scenario(*docs).capabilities["browse"]
    assert browse.logical is Truth.TRUE
    assert not browse.capacity_verified and not browse.switching_verified and not browse.business_verified


def test_invalid_scenario() -> None:
    docs = nominal()
    docs[3]["spec"]["failed_domains"] = ["missing"]
    with pytest.raises(ContractInputError):
        evaluate_scenario(*docs)
    docs[3]["spec"].update(failed_domains=[], failed_components=["api-a"], unknown_components=["api-a"])
    with pytest.raises(ContractInputError):
        evaluate_scenario(*docs)
