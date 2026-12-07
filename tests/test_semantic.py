import json
from pathlib import Path

import pytest

from resilience_engine.contract_inputs import ContractInputError
from resilience_engine.semantic import validate_bundle

FIXTURES = Path(__file__).parent / "fixtures"


def bundle(provider: str) -> list:
    names = ["application", "objectives", f"{provider}-architecture",
             f"{provider}-scenario", f"{provider}-catalog"]
    return [json.loads((FIXTURES / f"{name}.json").read_text()) for name in names]


@pytest.mark.parametrize("provider", ["azure", "aws"])
def test_bundle(provider: str) -> None:
    validate_bundle(*bundle(provider))


@pytest.mark.parametrize("provider", ["azure", "aws"])
def test_unresolved_operation(provider: str) -> None:
    docs = bundle(provider)
    docs[2]["spec"]["components"][0]["operation_dependencies"] = [
        {"operation": "connect", "requires": {"ref": "missing"}}
    ]
    with pytest.raises(ContractInputError):
        validate_bundle(*docs)


def test_duplicate_identity() -> None:
    docs = bundle("azure")
    docs[2]["spec"]["components"].append(docs[2]["spec"]["components"][0])
    with pytest.raises(ContractInputError):
        validate_bundle(*docs)
