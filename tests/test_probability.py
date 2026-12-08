from fractions import Fraction

import pytest
from hypothesis import given
from hypothesis import strategies as st

from resilience_engine.probability import calculate


def model(values: dict[str, str], independent: bool = True) -> dict:
    return {"schema_version": "1.0", "kind": "architecture", "id": "test",
            "spec": {"application": "test", "components": [
                {"id": k, "kind": "application", "domains": [], "probability": v,
                 "measurement_basis": "time", "window_seconds": 100, "evidence": ["ev"]}
                for k, v in values.items()], "bindings": [], "failure_domains": [],
                "evidence": [{"id": "ev", "provenance": "declared", "description": "Test inputs"}],
                "assumptions": [{"id": "ind", "kind": "mutual-independence",
                                 "components": list(values), "rationale": "Synthetic independent events",
                                 "evidence": ["ev"]}] if independent else []}}


def ref(k: str) -> dict:
    return {"ref": k}


def calc(doc: dict, expr: dict, verified: bool = True):
    return calculate(doc, expr, measurement_basis="time", window_seconds=100,
                     alternatives_verified=verified)


@pytest.mark.parametrize("op,expected", [("all_of", "0.997002999"), ("any_of", "0.999999999")])
def test_independent(op: str, expected: str) -> None:
    doc = model(dict.fromkeys("abc", "0.999"))
    result = calc(doc, {op: [ref(k) for k in "abc"]})
    assert result.probability == Fraction(expected)
    assert result.assumptions == ("ind",)


def test_math02_and_shared_math03() -> None:
    doc = model({"a": "0.999", "b": "0.999", "db": "0.9995"})
    expr = {"any_of": [ref("a"), ref("b")]}
    assert calc(doc, expr).probability == Fraction("0.999999")
    for c in doc["spec"]["components"][:2]:
        c["requires"] = ref("db")
    assert calc(doc, expr).probability == Fraction("0.9994990005")


@pytest.mark.parametrize("op", ["all_of", "any_of"])
def test_math06_07_identity(op: str) -> None:
    assert calc(model({"a": "0.7"}, False), {op: [ref("a"), ref("a")]}).probability == Fraction("0.7")


def test_refusals() -> None:
    expr = {"any_of": [ref("a"), ref("b")]}
    assert calc(model({"a": "0.9", "b": "0.9"}, False), expr).probability is None
    doc = model({"a": "0.9", "b": "0.9"})
    assert calc(doc, expr, False).probability is None
    doc["spec"]["components"][1]["window_seconds"] = 200
    assert calc(doc, expr).probability is None


def test_math10_overlap() -> None:
    doc = model(dict.fromkeys("abc", "0.9"))
    expr = {"any_of": [{"all_of": [ref(x) for x in pair]} for pair in ("ab", "bc", "ac")]}
    assert calc(doc, expr).probability is None


@given(st.integers(0, 1000), st.integers(0, 1000), st.integers(0, 1000))
def test_exact_invariants(a: int, b: int, c: int) -> None:
    def decimal(n: int) -> str:
        return f"{n // 1000}.{n % 1000:03d}"
    doc = model({"a": decimal(a), "b": decimal(b)})
    for op in ("all_of", "any_of"):
        expr = {op: [ref("a"), ref("b")]}
        p = calc(doc, expr).probability
        assert p is not None and 0 <= p <= 1
        assert p == calc(doc, {op: [ref("b"), ref("a")]}).probability
        doc2 = model({"a": decimal(max(a, c)), "b": decimal(b)})
        q = calc(doc2, expr).probability
        assert q is not None and q >= p
