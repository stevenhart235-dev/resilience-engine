"""Integrated exit vectors: real CLI and report paths, not helper-only arithmetic."""
import json
from pathlib import Path

import pytest
from test_scenario import bundle

from resilience_engine.cli import main


@pytest.mark.parametrize("provider", ["azure", "aws"])
@pytest.mark.parametrize("mode", ["series", "bounds", "repeat", "alternative"])
def test_exit_probability_vectors(provider: str, mode: str, tmp_path: Path,
                                  capsys: pytest.CaptureFixture[str]) -> None:
    docs = bundle(provider)
    arch = docs[2]["spec"]
    arch["evidence"].append({"id": "audit-ev", "provenance": "declared", "description": "Synthetic vector"})
    keys = ["audit-a", "audit-b", "audit-c"]
    arch["components"].extend([
        {"id": key, "kind": "application", "domains": [], "probability": "0.999",
         "measurement_basis": "time", "window_seconds": 2592000, "evidence": ["audit-ev"]}
        for key in keys
    ])
    arch["assumptions"] = []
    binding = next(b for b in arch["bindings"] if b["capability"] == "order")
    if mode == "series":
        arch["assumptions"] = [{"id": "audit-ind", "kind": "mutual-independence",
                                "components": keys, "rationale": "Synthetic independent events",
                                "evidence": ["audit-ev"]}]
        binding["required"] = {"all_of": [{"ref": k} for k in keys]}
    elif mode == "bounds":
        binding["required"] = {"all_of": [{"ref": k} for k in keys[:2]]}
    elif mode == "repeat":
        binding["required"] = {"all_of": [{"ref": keys[0]}, {"ref": keys[0]}]}
    else:
        binding["required"] = {"any_of": [{"ref": k} for k in keys[:2]]}
    paths = []
    for i, doc in enumerate(docs):
        path = tmp_path / f"{i}.json"
        path.write_text(json.dumps(doc))
        paths.append(str(path))
    assert main(["validate", *paths]) == 0
    capsys.readouterr()
    assert main(["evaluate", *paths, "--format", "json"]) == 0
    output = capsys.readouterr().out
    report = json.loads(output)
    item = next(o for o in report["result"]["objective_results"] if o["objective"] == "order-availability")
    assert item["outcome"] == "indeterminate"
    assert "Exact error budget: 1296/5 seconds" in item["explanation"]
    if mode == "series":
        assert "997002999/1000000000" in item["explanation"]
        assert "audit-ind" in item["explanation"]
    elif mode == "bounds":
        assert "499/500" in item["explanation"] and "999/1000" in item["explanation"]
    elif mode == "repeat":
        assert "999/1000" in item["explanation"]
    else:
        assert item["method_status"] == "unsupported"
        assert "capacity and switching" in item["explanation"]
    assert main(["evaluate", *reversed(paths), "--format", "json"]) == 0
    assert capsys.readouterr().out == output
