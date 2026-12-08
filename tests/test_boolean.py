from itertools import product

import pytest
from hypothesis import given
from hypothesis import strategies as st

from resilience_engine.boolean import DependencyEvaluator, Truth, all_of, any_of, evaluate

F, U, T = Truth.FALSE, Truth.UNKNOWN, Truth.TRUE


@pytest.mark.parametrize("a,b", list(product(Truth, repeat=2)))
def test_truth_tables(a: Truth, b: Truth) -> None:
    order = [F, U, T]
    assert all_of([a, b]) is order[min(order.index(a), order.index(b))]
    assert any_of([a, b]) is order[max(order.index(a), order.index(b))]


@given(st.lists(st.sampled_from(list(Truth)), min_size=1))
def test_math08_prop14(values: list[Truth]) -> None:
    assert all_of([*values, F, U]) is F


@given(st.lists(st.sampled_from(list(Truth)), min_size=1))
def test_math09_prop15(values: list[Truth]) -> None:
    assert any_of([*values, T, U]) is T


@given(st.lists(st.sampled_from(list(Truth)), min_size=1))
def test_permutation(values: list[Truth]) -> None:
    assert all_of(values) is all_of(reversed(values))
    assert any_of(values) is any_of(reversed(values))


@pytest.mark.parametrize("db", list(Truth))
def test_shared_nested_dependency(db: Truth) -> None:
    components = {"a": {"requires": {"ref": "db"}},
                  "b": {"requires": {"ref": "db"}}, "db": {}}
    engine = DependencyEvaluator(components, {"a": T, "b": T, "db": db})
    expr = {"any_of": [{"ref": "a"}, {"ref": "b"}]}
    assert engine.expression(expr) is db
    assert engine.expression({"all_of": [expr, {"ref": "db"}]}) is db


def test_missing_state_unknown_and_candidate_isolation() -> None:
    assert DependencyEvaluator({"a": {}}, {}).component("a") is U
    assert DependencyEvaluator({"a": {}}, {"a": T}).component("a") is T
    assert DependencyEvaluator({"a": {}}, {"a": F}).component("a") is F


def test_invalid_references_and_cycle() -> None:
    with pytest.raises(ValueError, match="unresolved"):
        DependencyEvaluator({}, {}).component("a")
    with pytest.raises(ValueError, match="cyclic"):
        DependencyEvaluator({"a": {"requires": {"ref": "a"}}}, {}).component("a")
    with pytest.raises(ValueError, match="empty"):
        evaluate({"all_of": []}, lambda _: T)
