import json
from pathlib import Path

import yaml
from hypothesis import given
from hypothesis import strategies as st

from resilience_engine.canonical import fingerprint
from resilience_engine.contract_inputs import parse_document

FIXTURES = Path(__file__).parent / "fixtures"


@given(st.permutations([0, 1, 2, 3]))
def test_capability_order(order: list[int]) -> None:
    doc = json.loads((FIXTURES / "application.json").read_text())
    original = fingerprint(doc)
    caps = doc["spec"]["capabilities"]
    doc["spec"]["capabilities"] = [caps[i] for i in order]
    assert fingerprint(doc) == original


def test_yaml_json_equivalence() -> None:
    doc = json.loads((FIXTURES / "objectives.json").read_text())
    assert fingerprint(parse_document(yaml.safe_dump(doc), "yaml")) == fingerprint(doc)
    original = fingerprint(doc)
    doc["spec"]["objectives"][0]["target_probability"] += "0"
    assert fingerprint(parse_document(json.dumps(doc), "json")) == original


def test_meaningful_change() -> None:
    doc = json.loads((FIXTURES / "application.json").read_text())
    original = fingerprint(doc)
    doc["spec"]["capabilities"][0]["success_criteria"] = ["different"]
    assert fingerprint(doc) != original


def test_recovery_order_is_significant() -> None:
    doc = json.loads((FIXTURES / "azure-scenario.json").read_text())
    doc["spec"]["recovery_steps"] = [
        {"id": "first", "seconds": 10, "duration_kind": "estimate",
         "restoration": "infrastructure", "evidence": []},
        {"id": "second", "seconds": 20, "duration_kind": "estimate",
         "restoration": "business", "evidence": []},
    ]
    original = fingerprint(doc)
    doc["spec"]["recovery_steps"].reverse()
    assert fingerprint(doc) != original


def test_execution_metadata_excluded() -> None:
    doc = json.loads((FIXTURES / "report.json").read_text())
    original = fingerprint(doc)
    doc["execution_metadata"] = {"duration_ms": 100}
    assert fingerprint(doc) == original
