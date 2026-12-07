import json
from pathlib import Path

import pytest

from resilience_engine.contract_inputs import ContractInputError
from resilience_engine.report_contract import validate_report
from resilience_engine.semantic import validate_bundle

FIXTURES = Path(__file__).parent / "fixtures"


def load(*names: str) -> list:
    return [json.loads((FIXTURES / f"{name}.json").read_text()) for name in names]


@pytest.mark.parametrize("provider", ["azure", "aws"])
@pytest.mark.parametrize("case", ["cycle", "missing-domain", "derived", "recovery", "conflict"])
def test_invalid_bundle(provider: str, case: str) -> None:
    docs = load("application", "objectives", f"{provider}-architecture",
                f"{provider}-scenario", f"{provider}-catalog")
    arch, scenario = docs[2]["spec"], docs[3]["spec"]
    if case == "cycle":
        x = arch["components"][0]
        x["requires"] = {"ref": x["id"]}
    elif case == "missing-domain":
        arch["components"][0]["domains"] = ["missing"]
    elif case == "derived":
        arch["evidence"] = [{"id": "bad", "provenance": "derived", "description": "No inputs"}]
    elif case == "recovery":
        scenario["recovery_observations"][0].update(duration_seconds=10, duration_kind="measured")
    else:
        scenario["failed_components"] = scenario["unknown_components"]
    with pytest.raises(ContractInputError):
        validate_bundle(*docs)


def test_report_bounds_integration() -> None:
    docs = load("report", "application", "objectives", "azure-scenario", "patterns")
    x = docs[0]["result"]["objective_results"][0]
    x.update(objective="order-availability", method_status="evaluated", outcome="indeterminate",
             bounds={"lower": {"numerator": "999", "denominator": "1000", "decimal": "0.999"},
                     "upper": {"numerator": "1", "denominator": "1", "decimal": "1"}})
    validate_report(*docs)
    x["outcome"] = "satisfied_under_model"
    with pytest.raises(ContractInputError):
        validate_report(*docs)
