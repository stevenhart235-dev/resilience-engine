"""Exact independent-event calculations and two-event dependence bounds."""
from dataclasses import dataclass
from fractions import Fraction
from math import prod
from typing import Any

from .contract_inputs import structurally_validate
from .semantic import evidence_check, index

# Immutable expression nodes: ("ref", identity) or (operator, tuple of nodes).
Node = tuple[str, Any]


class Unsupported(ValueError):
    """A valid logical model cannot be quantified by this method."""


@dataclass(frozen=True)
class Result:
    probability: Fraction | None
    reason: str | None
    assumptions: tuple[str, ...] = ()
    bounds: tuple[Fraction, Fraction] | None = None
    evidence: tuple[str, ...] = ()

    @property
    def method(self) -> str:
        if self.probability is not None:
            return "exact"
        return "bounded" if self.bounds is not None else "unsupported"


def combine(op: str, nodes: list[Node]) -> Node:
    flat: set[Node] = set()
    for node in nodes:
        flat.update(node[1] if node[0] == op else (node,))
    if not flat:
        raise Unsupported("empty expression")
    if len(flat) == 1:
        return next(iter(flat))
    # Factor common required terms across alternatives (and its dual).
    dual = "all_of" if op == "any_of" else "any_of"
    terms = [set(n[1]) if n[0] == dual else {n} for n in flat]
    common = set.intersection(*terms)
    if common:
        remainder = [t - common for t in terms]
        if any(not t for t in remainder):
            return combine(dual, list(common))
        return combine(dual, [*common, combine(op, [combine(dual, list(t)) for t in remainder])])
    return op, tuple(sorted(flat, key=repr))


def identities(node: Node) -> set[str]:
    if node[0] == "ref":
        return {node[1]}
    return set().union(*(identities(n) for n in node[1]))


def calculate(architecture: dict[str, Any], expression: dict[str, Any], *,
              measurement_basis: str, window_seconds: int,
              measurement_population: str | None = None,
              alternatives_verified: bool = False) -> Result:
    """Evaluate validated architecture marginals under explicit scoped assumptions.

    alternatives_verified is a caller-supplied assertion of logical sufficiency,
    capacity and switching, not inferred from topology. Production evidence
    binding is required before the report layer can supply this assertion.
    """
    structurally_validate(architecture)
    if architecture["kind"] != "architecture":
        raise ValueError("expected architecture")
    spec = architecture["spec"]
    components = index(spec["components"])
    evidence = evidence_check(spec["evidence"])
    assumptions = index(spec["assumptions"])
    domains = index(spec["failure_domains"])
    active: set[str] = set()
    cache: dict[str, Node] = {}
    used: set[str] = set()
    steps = 0
    referenced: set[str] = set()

    def expand(expr: dict[str, Any]) -> Node:
        nonlocal steps
        steps += 1
        if steps > 4096:
            raise Unsupported("expression expansion limit")
        if len(expr) != 1:
            raise Unsupported("invalid expression")
        if "ref" in expr:
            key = expr["ref"]
            if key in active or key not in components:
                raise Unsupported("cyclic or unresolved component")
            if key in cache:
                return cache[key]
            component = components[key]
            if component.get("operation_dependencies"):
                raise Unsupported("operation-specific dependency context required")
            active.add(key)
            try:
                node: Node = ("ref", key)
                if "requires" in component:
                    node = combine("all_of", [node, expand(component["requires"])])
                cache[key] = node
                return node
            finally:
                active.remove(key)
        op, children = next(iter(expr.items()))
        if op not in ("all_of", "any_of") or not children:
            raise Unsupported("unsupported expression")
        if op == "any_of" and not alternatives_verified:
            raise Unsupported("alternative capacity and switching not established")
        return combine(op, [expand(child) for child in children])

    def exposure(key: str) -> set[str]:
        result: set[str] = set()
        for domain in components[key]["domains"]:
            chain: set[str] = set()
            while domain is not None:
                if domain in chain or domain not in domains:
                    raise Unsupported("invalid failure domain hierarchy")
                chain.add(domain)
                domain = domains[domain].get("parent")
            result.update(chain)
        return result

    def independence(keys: set[str]) -> None:
        seen: set[str] = set()
        for key in sorted(keys):
            current = exposure(key)
            if seen & current:
                raise Unsupported("shared failure domain conflicts with independence")
            seen.update(current)
        for identity, assumption in sorted(assumptions.items()):
            if (assumption["kind"] == "mutual-independence"
                    and keys <= set(assumption["components"])
                    and set(assumption["components"]) <= components.keys()
                    and assumption["rationale"].strip()
                    and assumption["evidence"]
                    and set(assumption["evidence"]) <= evidence.keys()):
                referenced.update(assumption["evidence"])
                used.add(identity)
                return
        raise Unsupported("applicable mutual independence not established: missing or invalid scope, rationale or evidence")

    def evaluate(node: Node) -> Fraction:
        op, value = node
        if op == "ref":
            component = components[value]
            if ("probability" not in component or not component.get("evidence")
                    or not set(component["evidence"]) <= evidence.keys()
                    or component.get("measurement_basis") != measurement_basis
                    or component.get("window_seconds") != window_seconds
                    or component.get("measurement_population") != measurement_population
                    or window_seconds <= 0):
                raise Unsupported("missing or incompatible probability evidence/context")
            referenced.update(component["evidence"])
            p = Fraction(component["probability"])
            if not 0 <= p <= 1:
                raise Unsupported("probability outside unit interval")
            return p
        seen: set[str] = set()
        for child in value:
            keys = identities(child)
            if seen & keys:
                raise Unsupported("unsupported overlapping dependency expression")
            seen.update(keys)
        independence(seen)
        probabilities = [evaluate(child) for child in value]
        result = prod(probabilities, start=Fraction(1)) if op == "all_of" else (
            1 - prod((1 - p for p in probabilities), start=Fraction(1)))
        if max(result.numerator.bit_length(), result.denominator.bit_length()) > 12000:
            raise Unsupported("exact arithmetic limit")
        return result

    try:
        node = expand(expression)
        # Bounds are deliberately limited to two distinct atomic events.
        op, children = node
        if op in ("all_of", "any_of") and len(children) == 2 and all(
                child[0] == "ref" for child in children):
            keys = identities(node)
            applicable = [a for a in assumptions.values() if keys <= set(a["components"])]
            # A partial declaration touching these events is not silently treated
            # as absence of an independence claim.
            if not applicable and any(keys & set(a["components"]) for a in assumptions.values()):
                raise Unsupported("incomplete independence assumption for requested events")
            if not applicable:
                # Shared exposure is permitted for unknown dependence, but malformed
                # domain hierarchies are not.
                for key in keys:
                    exposure(key)
                a, b = (evaluate(child) for child in children)
                lo, hi = ((max(Fraction(0), a + b - 1), min(a, b)) if op == "all_of"
                          else (max(a, b), min(Fraction(1), a + b)))
                return Result(None, None, bounds=(lo, hi), evidence=tuple(sorted(referenced)))
        return Result(evaluate(node), None, tuple(sorted(used)), evidence=tuple(sorted(referenced)))
    except (Unsupported, RecursionError) as error:
        return Result(None, str(error) if isinstance(error, Unsupported) else "dependency depth limit",
                      tuple(sorted(used)), evidence=tuple(sorted(referenced)))
