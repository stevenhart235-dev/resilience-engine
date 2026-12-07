"""Contract-only fixture checks: no reliability evaluator is invoked."""
import json
from fractions import Fraction
from pathlib import Path

import pytest
from jsonschema import Draft202012Validator

from resilience_engine.contract_inputs import (
    ContractInputError,
    parse_document,
    structurally_validate,
)

FIXTURES = Path(__file__).parent / "fixtures"
SCHEMAS = Path(__file__).resolve().parents[1] / "schemas"
DOCUMENTS = [
    "application", "objectives", "azure-architecture", "azure-scenario",
    "azure-catalog", "aws-architecture", "aws-scenario", "aws-catalog",
    "patterns", "report",
]


@pytest.mark.parametrize("name", DOCUMENTS)
def test_fixture_matches_draft_schema(name: str) -> None:
    document = json.loads((FIXTURES / f"{name}.json").read_text(encoding="utf-8"))
    structurally_validate(document)


@pytest.mark.parametrize("name", sorted(p.stem for p in SCHEMAS.glob("*.json")))
def test_draft_schema_is_valid(name: str) -> None:
    schema = json.loads((SCHEMAS / f"{name}.json").read_text(encoding="utf-8"))
    Draft202012Validator.check_schema(schema)


def test_both_providers_share_capability_ids() -> None:
    application = json.loads((FIXTURES / "application.json").read_text())
    expected = {c["id"] for c in application["spec"]["capabilities"]}
    for provider in ("azure", "aws"):
        arch = json.loads((FIXTURES / f"{provider}-architecture.json").read_text())
        assert {b["capability"] for b in arch["spec"]["bindings"]} == expected
        assert arch["spec"]["application"] == application["id"]


def test_provider_facts_not_verified() -> None:
    for provider in ("azure", "aws"):
        catalog = json.loads((FIXTURES / f"{provider}-catalog.json").read_text())
        assert all(p["status"] == "illustrative" for p in catalog["spec"]["profiles"])


def test_failed_vs_unknown_are_distinct() -> None:
    for provider in ("azure", "aws"):
        scenario = json.loads((FIXTURES / f"{provider}-scenario.json").read_text())
        assert not set(scenario["spec"]["failed_components"]) & set(
            scenario["spec"]["unknown_components"]
        )


def test_reference_math_not_production_evaluator() -> None:
    a = Fraction("0.999")
    d = Fraction("0.9995")
    expected = {
        "math-01": a**3,
        "math-02": 1 - (1 - a) ** 2,
        "math-03": d * (1 - (1 - a) ** 2),
        "math-11": (1 - Fraction("0.9999")) * 43200,
        "math-12": (1 - Fraction("0.999")) * 1000000,
    }
    fixture = json.loads((FIXTURES / "analytical.json").read_text())
    by_id = {c["id"]: c for c in fixture["cases"]}
    for key, actual in expected.items():
        assert actual == Fraction(by_id[key]["expected"])


@pytest.mark.parametrize("value", ["yes", "01", "0.999", "NaN"])
def test_ambiguous_yaml_scalar_rejected(value: str) -> None:
    with pytest.raises(ContractInputError):
        parse_document(f"x: {value}", "yaml")
