import json
from pathlib import Path

import pytest

from resilience_engine.cli import main

FIXTURES = Path(__file__).parent / "fixtures"


def paths(provider: str) -> list[str]:
    return [str(FIXTURES / f"{name}.json") for name in
            ("application", "objectives", f"{provider}-architecture",
             f"{provider}-scenario", f"{provider}-catalog")]


@pytest.mark.parametrize("provider", ["azure", "aws"])
def test_cli_bundle(provider: str, capsys: pytest.CaptureFixture[str]) -> None:
    assert main(["validate", *paths(provider), "--format", "json"]) == 0
    assert json.loads(capsys.readouterr().out)["status"] == "semantically_valid"


def test_cli_report() -> None:
    assert main(["validate", *paths("azure"), str(FIXTURES / "patterns.json"),
                 str(FIXTURES / "report.json")]) == 0


def test_cli_missing_bundle_document() -> None:
    assert main(["validate", *paths("azure")[:-1]]) == 4


def test_cli_diagnostics(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    p = tmp_path / "bad.yaml"
    assert main(["validate", str(p)]) == 5
    p.write_text("a: [")
    assert main(["validate", str(p)]) == 3
    p.write_text("x: " + "[" * 70 + "0" + "]" * 70)
    assert main(["validate", str(p)]) == 3
    p.write_text("x" * 1000001)
    assert main(["validate", str(p)]) == 3
    assert not capsys.readouterr().out
