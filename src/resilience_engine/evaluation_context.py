"""Scoped supplementary assertions; never business-success evidence."""
import hashlib
from typing import Any

from .canonical import serialize
from .contract_inputs import ContractInputError, structurally_validate


def expression_identity(expr: Any, components: dict[str, Any]) -> str:
    def canonical(node: Any) -> Any:
        if "ref" in node:
            return node
        op, children = next(iter(node.items()))
        return {op: sorted((canonical(c) for c in children), key=serialize)}
    reachable: dict[str, Any] = {}

    def visit(node: Any) -> None:
        if "ref" in node:
            key = node["ref"]
            if key in reachable:
                return
            component = components[key]
            required = component.get("requires")
            reachable[key] = {
                "requires": canonical(required) if required is not None else None,
                "operation_dependencies": sorted(
                    ({"operation": op["operation"], "requires": canonical(op["requires"])}
                     for op in component.get("operation_dependencies", [])), key=serialize),
            }
            if required is not None:
                visit(required)
            for op in component.get("operation_dependencies", []):
                visit(op["requires"])
            return
        for child in next(iter(node.values())):
            visit(child)

    visit(expr)
    return "sha256:" + hashlib.sha256(
        serialize({"root": canonical(expr), "reachable": reachable}).encode()).hexdigest()


def branch_identities(expr: Any, components: dict[str, Any]) -> list[str]:
    branches: set[str] = set()
    visited: set[str] = set()

    def walk(node: Any) -> None:
        if "ref" in node:
            key = node["ref"]
            if key not in visited:
                visited.add(key)
                if "requires" in components[key]:
                    walk(components[key]["requires"])
                for op in components[key].get("operation_dependencies", []):
                    walk(op["requires"])
            return
        op, children = next(iter(node.items()))
        for child in children:
            if op == "any_of":
                branches.add(expression_identity(child, components))
            walk(child)
    walk(expr)
    return sorted(branches)


def validate_context(context: Any, app: Any, objectives: Any, architecture: Any) -> tuple[dict[str, Any], dict[str, Any]]:
    if context is None:
        return {}, {}
    structurally_validate(context)
    if context["kind"] != "evaluation_context" or context["spec"]["architecture"] != architecture["id"]:
        raise ContractInputError("evaluation context candidate mismatch")
    spec = architecture["spec"]
    evidence = {e["id"]: e for e in spec["evidence"]}
    bindings = {b["capability"]: b["required"] for b in spec["bindings"]}
    components = {c["id"]: c for c in spec["components"]}
    definitions = {o["id"]: o for o in objectives["spec"]["objectives"]}
    occurrences: dict[str, Any] = {}
    alternatives: dict[str, Any] = {}

    def check_refs(entry: Any) -> None:
        if not set(entry["evidence"]) <= evidence.keys():
            raise ContractInputError("unresolved context evidence")

    for entry in context["spec"]["occurrences"]:
        key = entry["objective"]
        o = definitions.get(key)
        check_refs(entry)
        if (key in occurrences or o is None or o["kind"] != "availability" or o["basis"] != "occurrences"
                or entry["application"] != app["id"] or entry["capability"] != o["capability"]
                or entry["window_seconds"] != o["window_seconds"]
                or set(entry["success_criteria"]) != set(o["success_criteria"])):
            raise ContractInputError("duplicate or mismatched occurrence context")
        occurrences[key] = entry
    for entry in context["spec"]["alternatives"]:
        cap = entry["capability"]
        check_refs(entry)
        expr = bindings.get(cap)
        if expr is None or entry["expression"] != expression_identity(expr, components):
            raise ContractInputError("alternative expression mismatch")
        branches = branch_identities(expr, components)
        if not branches or set(entry["branches"]) != set(branches):
            raise ContractInputError("incomplete alternative branch coverage")
        matches = [o for o in definitions.values() if o["kind"] == "availability"
                   and o["capability"] == cap and o["basis"] == entry["basis"]
                   and o["window_seconds"] == entry["window_seconds"]
                   and entry["population"] == (occurrences.get(o["id"], {}).get("population")
                                                if o["basis"] == "occurrences" else None)
                   and (o["basis"] == "time" or o["id"] in occurrences)]
        if not matches:
            raise ContractInputError("alternative measurement context mismatch")
        for o in matches:
            if o["id"] in alternatives:
                raise ContractInputError("duplicate alternative context")
            alternatives[o["id"]] = entry
    return alternatives, occurrences
