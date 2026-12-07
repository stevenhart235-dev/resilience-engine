import json
from pathlib import Path

import pytest

from resilience_engine.contract_inputs import ContractInputError
from resilience_engine.semantic import validate_bundle

FIXTURES = Path(__file__).parent / "fixtures"


@pytest.mark.parametrize("provider", ["azure", "aws"])
@pytest.mark.parametrize("mutation", ["none", "scope", "provenance", "scenario", "value"])
def test_recovery_evidence(provider: str, mutation: str) -> None:
    docs = [json.loads((FIXTURES / f"{name}.json").read_text()) for name in
            ("application", "objectives", f"{provider}-architecture",
             f"{provider}-scenario", f"{provider}-catalog")]
    obs = docs[3]["spec"]["recovery_observations"][0]
    claim = {"scenario": docs[3]["id"], "capability": obs["capability"],
             "metric": "duration", "value": 10, "kind": "measured",
             "data_scope": obs["data_scope"]}
    ev = {"id": "measurement", "provenance": "measured", "description": "Synthetic test",
          "source": "Synthetic fixture", "recovery_claim": claim}
    docs[2]["spec"]["evidence"].append(ev)
    obs.update(duration_seconds=10, duration_kind="measured",
               evidence=["measurement"], claims=["measurement"])
    if mutation == "scope":
        claim["data_scope"] = "other data"
    elif mutation == "provenance":
        ev["provenance"] = "declared"
    elif mutation == "scenario":
        claim["scenario"] = "other-scenario"
    elif mutation == "value":
        claim["value"] = 11
    if mutation == "none":
        validate_bundle(*docs)
    else:
        with pytest.raises(ContractInputError):
            validate_bundle(*docs)


def test_prerequisite_type_not_applicability() -> None:
    docs = [json.loads((FIXTURES / f"{name}.json").read_text()) for name in
            ("application", "objectives", "azure-architecture", "azure-scenario", "azure-catalog")]
    component = docs[2]["spec"]["components"][0]
    component["configuration"] = {"configuration-verified": False}
    validate_bundle(*docs)
    component["configuration"]["configuration-verified"] = 0
    with pytest.raises(ContractInputError):
        validate_bundle(*docs)
