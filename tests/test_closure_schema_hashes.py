"""Compare against hashes computed from the original S1.4B ZIP, not repository copies."""
import hashlib
import json
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
HASHES = json.loads((ROOT / "tests" / "closure-schema-hashes.json").read_text())


@pytest.mark.parametrize("kind", sorted(HASHES))
def test_original_closure_schema(kind: str) -> None:
    doc = json.loads((ROOT / "schemas" / f"{kind}.json").read_text())
    canonical = json.dumps(doc, sort_keys=True, separators=(",", ":"))
    assert hashlib.sha256(canonical.encode()).hexdigest() == HASHES[kind]
