from fractions import Fraction

from hypothesis import given
from hypothesis import strategies as st


@given(st.integers(0, 10000), st.integers(0, 10000))
def test_reference_independence_within_bounds(a: int, b: int) -> None:
    x, y = Fraction(a, 10000), Fraction(b, 10000)
    assert max(0, x + y - 1) <= x * y <= min(x, y)
    assert max(x, y) <= 1 - (1 - x) * (1 - y) <= min(1, x + y)
