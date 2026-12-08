"""Strong Kleene evaluation of validated, candidate-scoped dependencies."""
from collections.abc import Callable, Iterable, Mapping
from copy import deepcopy
from enum import Enum
from typing import Any


class Truth(Enum):
    FALSE = "false"
    UNKNOWN = "unknown"
    TRUE = "true"


def all_of(values: Iterable[Truth]) -> Truth:
    unknown = False
    for value in values:
        if value is Truth.FALSE:
            return Truth.FALSE
        unknown |= value is Truth.UNKNOWN
    return Truth.UNKNOWN if unknown else Truth.TRUE


def any_of(values: Iterable[Truth]) -> Truth:
    unknown = False
    for value in values:
        if value is Truth.TRUE:
            return Truth.TRUE
        unknown |= value is Truth.UNKNOWN
    return Truth.UNKNOWN if unknown else Truth.FALSE


def evaluate(expression: Mapping[str, Any], resolve: Callable[[str], Truth]) -> Truth:
    """Evaluate logical sufficiency only; no capacity or switching inference."""
    if len(expression) != 1:
        raise ValueError("expected exactly one expression operator")
    if "ref" in expression:
        return resolve(expression["ref"])
    for operator, combine in (("all_of", all_of), ("any_of", any_of)):
        if operator in expression:
            children = expression[operator]
            if not children:
                raise ValueError("empty dependency expression")
            return combine(evaluate(child, resolve) for child in children)
    raise ValueError("unsupported dependency operator")


class DependencyEvaluator:
    """One instance per candidate and state snapshot; memoize by component ID."""

    def __init__(self, components: Mapping[str, Mapping[str, Any]],
                 states: Mapping[str, Truth]) -> None:
        self._components = {key: deepcopy(dict(value)) for key, value in components.items()}
        self._states = dict(states)
        self._cache: dict[str, Truth] = {}
        self._active: set[str] = set()
        if self._states.keys() - self._components.keys():
            raise ValueError("unknown component state identity")

    def component(self, identity: str) -> Truth:
        if identity not in self._components:
            raise ValueError(f"unresolved component: {identity}")
        if identity in self._cache:
            return self._cache[identity]
        if identity in self._active:
            raise ValueError("cyclic dependency")
        self._active.add(identity)
        try:
            local = self._states.get(identity, Truth.UNKNOWN)
            requires = self._components[identity].get("requires")
            result = local if requires is None else all_of(
                (local, evaluate(requires, self.component)))
            self._cache[identity] = result
            return result
        finally:
            self._active.remove(identity)

    def expression(self, expression: Mapping[str, Any]) -> Truth:
        return evaluate(expression, self.component)
