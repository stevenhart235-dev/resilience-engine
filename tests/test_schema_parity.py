import json
from pathlib import Path

from hypothesis import given
from hypothesis import strategies as st

from resilience_engine.report_contract import exact

ROOT = Path(__file__).resolve().parents[1]


def test_packaged_schemas_identical() -> None:
    for path in (ROOT / "schemas").glob("*.json"):
        packaged = ROOT / "src" / "resilience_engine" / "schemas" / path.name
        assert json.loads(path.read_text()) == json.loads(packaged.read_text())


@given(st.integers(0, 1000000))
def test_exact_display(n: int) -> None:
    from fractions import Fraction

    f = Fraction(n, 1000000)
    q = {"numerator": str(f.numerator), "denominator": str(f.denominator),
         "decimal": f"{n // 1000000}.{n % 1000000:06d}"}
    assert exact(q) == f
