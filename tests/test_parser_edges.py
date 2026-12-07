import pytest

from resilience_engine.contract_inputs import ContractInputError, parse_document


@pytest.mark.parametrize("value", ["1e3", "+1", ".5", "1.", "TRUE", "2026-12-07", "0x10"])
def test_ambiguous_plain_scalar(value: str) -> None:
    with pytest.raises(ContractInputError):
        parse_document(f"x: {value}", "yaml")
    assert parse_document(f'x: "{value}"', "yaml") == {"x": value}
