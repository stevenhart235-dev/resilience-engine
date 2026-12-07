from pathlib import Path

from resilience_engine.cli import main
from resilience_engine.contract_inputs import ContractInputError, parse_document


def test_invalid_duplicate_json() -> None:
    try:
        parse_document('{"a":1,"a":2}', "json")
    except ContractInputError:
        pass
    else:
        raise AssertionError("duplicate keys should fail")


def test_invalid_yaml_alias() -> None:
    try:
        parse_document('x: &value 4', "yaml")
    except ContractInputError:
        pass
    else:
        raise AssertionError("aliases should fail")


def test_cli_structural(tmp_path: Path) -> None:
    document = tmp_path / "application.json"
    document.write_text(
        '{"schema_version":"1.0","kind":"application","id":"sample",'
        '"spec":{"capabilities":[{"id":"browse","success_criteria":["catalog-returned"]}]}}',
        encoding="utf-8",
    )
    assert main(["validate", str(document)]) == 0
    assert main(["evaluate"]) == 2
    assert main(["compare"]) == 2
