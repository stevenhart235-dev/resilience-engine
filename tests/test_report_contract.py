import json
from pathlib import Path

import pytest

from resilience_engine.contract_inputs import ContractInputError
from resilience_engine.report_contract import exact, validate_report

FIXTURES = Path(__file__).parent / "fixtures"


def documents() -> list:
    return [json.loads((FIXTURES / f"{name}.json").read_text()) for name in
            ("report", "application", "objectives", "azure-scenario", "patterns")]


def test_report() -> None:
    validate_report(*documents())


def test_exact_comparison_before_rounding() -> None:
    docs = documents()
    x = docs[0]["result"]["objective_results"][0]
    x.update(objective="order-availability", method_status="evaluated",
             outcome="not_satisfied_under_model",
             probability={"numerator": "9998999999999", "denominator": "10000000000000",
                          "decimal": "0.9999"})
    validate_report(*docs)
    x["outcome"] = "satisfied_under_model"
    with pytest.raises(ContractInputError):
        validate_report(*docs)


def test_outward_bounds() -> None:
    assert exact({"numerator": "1", "denominator": "3", "decimal": "0.333333333333"}, "lower")
    assert exact({"numerator": "1", "denominator": "3", "decimal": "0.333333333334"}, "upper")
    with pytest.raises(ContractInputError):
        exact({"numerator": "1", "denominator": "3", "decimal": "0.333333333333"}, "upper")
