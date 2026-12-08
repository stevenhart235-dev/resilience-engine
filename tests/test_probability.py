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
    assert calc(model({"a": "0.9", "b": "0.9"}, False), expr).method == "bounded"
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


@pytest.mark.parametrize("op,expected", [
    ("all_of", ("0.998", "0.999")), ("any_of", ("0.999", "1"))])
def test_math04_05_frechet(op: str, expected: tuple[str, str]) -> None:
    result = calc(model({"a": "0.999", "b": "0.999"}, False), {op: [ref("a"), ref("b")]})
    assert result.method == "bounded"
    assert result.bounds == tuple(map(Fraction, expected))
    assert result.probability is None
    assert result.evidence == ("ev",)
    assert not result.assumptions


def test_bounds_refusals() -> None:
    doc = model(dict.fromkeys("abc", "0.9"), False)
    assert calc(doc, {"all_of": [ref(k) for k in "abc"]}).method == "unsupported"
    assert calc(doc, {"all_of": [ref("a"), {"any_of": [ref("b"), ref("c")]}]}).method == "unsupported"
    doc["spec"]["components"][0].pop("probability")
    assert calc(doc, {"all_of": [ref("a"), ref("b")]}).method == "unsupported"


def test_contradictory_independence() -> None:
    doc = model({"a": "0.9", "b": "0.9"})
    doc["spec"]["failure_domains"] = [{"id": "shared", "kind": "region"}]
    for component in doc["spec"]["components"]:
        component["domains"] = ["shared"]
    expr = {"all_of": [ref("a"), ref("b")]}
    assert calc(doc, expr).method == "unsupported"
    doc["spec"]["assumptions"] = []
    assert calc(doc, expr).method == "bounded"


@given(st.integers(0, 100), st.integers(0, 100), st.integers(0, 100))
def test_frechet_properties(a: int, b: int, c: int) -> None:
    def decimal(n: int) -> str:
        return f"{n // 100}.{n % 100:02d}"
    values = {"a": decimal(a), "b": decimal(b)}
    for op in ("all_of", "any_of"):
        expr = {op: [ref("a"), ref("b")]}
        result = calc(model(values, False), expr)
        assert result.bounds is not None
        lo, hi = result.bounds
        assert 0 <= lo <= hi <= 1
        assert result == calc(model(values, False), {op: [ref("b"), ref("a")]})
        exact = calc(model(values), expr).probability
        assert exact is not None and lo <= exact <= hi
        larger = calc(model({"a": decimal(max(a, c)), "b": decimal(b)}, False), expr)
        assert larger.bounds is not None
        assert lo <= larger.bounds[0] and hi <= larger.bounds[1]
        # Each endpoint admits a nonnegative joint distribution with the given marginals.
        p, q = Fraction(a, 100), Fraction(b, 100)
        for endpoint in (lo, hi):
            intersection = endpoint if op == "all_of" else p + q - endpoint
            cells = (intersection, p - intersection, q - intersection, 1 - p - q + intersection)
            assert min(cells) >= 0 and sum(cells) == 1


@pytest.mark.parametrize("op", ["all_of", "any_of"])
def test_independence_distinctions(op: str) -> None:
    expr = {op: [ref("a"), ref("b")]}
    values = {"a": "0.8", "b": "0.9"}
    assert calc(model(values, False), expr).method == "bounded"
    exact = calc(model(values), expr)
    assert exact.method == "exact"
    assert exact.probability == Fraction("0.72" if op == "all_of" else "0.98")
    assert exact.assumptions == ("ind",)
    assert exact.evidence == ("ev",)
    for field, value in (("evidence", []), ("evidence", ["missing"]),
                         ("rationale", " "), ("components", ["a"]),
                         ("components", ["a", "b", "missing"])):
        doc = model(values)
        doc["spec"]["assumptions"][0][field] = value
        result = calc(doc, expr)
        assert result.method == "unsupported"
        assert result.bounds is None and result.probability is None
        assert result.reason and "independence" in result.reason


def test_unverified_or_refuses_even_bounds() -> None:
    result = calc(model({"a": "0.8", "b": "0.9"}, False),
                  {"any_of": [ref("a"), ref("b")]}, False)
    assert result.method == "unsupported"
    assert result.bounds is None
    assert result.reason and "capacity and switching" in result.reason


def test_supported_equivalent_expressions() -> None:
    doc = model({"a": "0.999", "b": "0.999", "db": "0.9995"})
    distributed = {"any_of": [{"all_of": [ref(k), ref("db")]} for k in ("a", "b")]}
    factored = {"all_of": [ref("db"), {"any_of": [ref("a"), ref("b")]}]}
    assert calc(doc, distributed).probability == calc(doc, factored).probability == Fraction("0.9994990005")
