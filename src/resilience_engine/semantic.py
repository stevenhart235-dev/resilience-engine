"""Cross-document contract consistency, not reliability evaluation."""
from typing import Any

from .contract_inputs import ContractInputError, structurally_validate


def index(items: list[dict[str, Any]], key: str = "id") -> dict[str, Any]:
    result: dict[str, Any] = {}
    for item in items:
        identity = item[key]
        if identity in result:
            raise ContractInputError(f"duplicate identity: {identity}")
        result[identity] = item
    return result


def subset(values: Any, registry: Any) -> None:
    missing = set(values) - set(registry)
    if missing:
        raise ContractInputError(f"unresolved references: {sorted(missing)}")


def refs(expression: dict[str, Any]) -> set[str]:
    if "ref" in expression:
        return {expression["ref"]}
    return set().union(*(refs(x) for x in next(iter(expression.values()))))


def acyclic(edges: dict[str, set[str]]) -> None:
    remaining = {k: set(v) for k, v in edges.items()}
    while remaining:
        leaves = {k for k, v in remaining.items() if not v}
        if not leaves:
            raise ContractInputError("dependency cycle")
        remaining = {k: v - leaves for k, v in remaining.items() if k not in leaves}


def evidence_check(items: list[dict[str, Any]]) -> dict[str, Any]:
    ev = index(items)
    edges = {}
    for key, item in ev.items():
        inputs = item.get("inputs", [])
        subset(inputs, ev)
        edges[key] = set(inputs)
        if item["provenance"] == "derived" and not inputs:
            raise ContractInputError("derived evidence requires inputs")
        if item["provenance"] in ("documented", "measured") and not item.get("source"):
            raise ContractInputError("evidence requires source")
    acyclic(edges)
    return ev


def validate_bundle(app: Any, objectives: Any, arch: Any, scenario: Any, catalog: Any) -> None:
    for doc, kind in zip((app, objectives, arch, scenario, catalog),
                         ("application", "objectives", "architecture", "scenario", "provider_catalog")):
        structurally_validate(doc)
        if doc["kind"] != kind:
            raise ContractInputError("unexpected document kind")
    a, o, b, t, c = [doc["spec"] for doc in (app, objectives, arch, scenario, catalog)]
    if o["application"] != app["id"] or b["application"] != app["id"] or t["architecture"] != arch["id"]:
        raise ContractInputError("document link mismatch")
    caps = index(a["capabilities"])
    components = index(b["components"])
    domains = index(b["failure_domains"])
    profiles = index(c["profiles"])
    ev = evidence_check(b["evidence"])
    cev = evidence_check(c["evidence"])
    bindings = index(b["bindings"], "capability")
    if set(bindings) != set(caps):
        raise ContractInputError("capability bindings mismatch")
    for x in index(o["objectives"]).values():
        subset([x["capability"]], caps)
        subset(x.get("success_criteria", []), caps[x["capability"]]["success_criteria"])
    edges = {}
    for key, x in components.items():
        subset(x["domains"], domains)
        subset(x.get("evidence", []), ev)
        if "profile" in x:
            subset([x["profile"]], profiles)
            for requirement in profiles[x["profile"]]["prerequisites"]:
                config_key = requirement["key"]
                config = x.get("configuration", {})
                if config_key in config and type(config[config_key]) is not type(requirement["equals"]):
                    raise ContractInputError("provider prerequisite configuration type mismatch")
        dependencies = refs(x["requires"]) if "requires" in x else set()
        for op in index(x.get("operation_dependencies", []), "operation").values():
            dependencies.update(refs(op["requires"]))
        subset(dependencies, components)
        edges[key] = dependencies
        if "probability" in x and not all(x.get(k) for k in ("window_seconds", "measurement_basis", "evidence")):
            raise ContractInputError("probability requires measurement context and evidence")
    acyclic(edges)
    parents = {k: {x["parent"]} if "parent" in x else set() for k, x in domains.items()}
    for v in parents.values():
        subset(v, domains)
    acyclic(parents)
    for key, x in bindings.items():
        subset(refs(x["required"]), components)
        subset(x["optional"], components)
        for y in index(x["degraded_states"]).values():
            subset(y["unavailable"], x["optional"])
            subset(y["satisfied_criteria"], caps[key]["success_criteria"])
    for x in index(b["assumptions"]).values():
        subset(x["components"], components)
        subset(x["evidence"], ev)
    for x in profiles.values():
        subset(x["evidence"], cev)
        index(x["prerequisites"], "key")
        if x["status"] == "validated" and not x["evidence"]:
            raise ContractInputError("validated profile requires evidence")
    subset(t["failed_components"], components)
    subset(t["unknown_components"], components)
    subset(t["failed_domains"], domains)
    if set(t["failed_components"]) & set(t["unknown_components"]):
        raise ContractInputError("conflicting scenario states")
    for x in index(t["recovery_steps"]).values():
        subset(x["evidence"], ev)
    for x in t["recovery_observations"]:
        subset([x["capability"]], caps)
        subset(x["evidence"], ev)
        claims = x.get("claims", [])
        subset(claims, x["evidence"])
        expected = []
        for field, kind, metric in (("duration_seconds", "duration_kind", "duration"),
                                    ("data_loss_seconds", "loss_kind", "data-loss")):
            if (x[field] is None) != (x[kind] == "unknown"):
                raise ContractInputError("inconsistent recovery observation")
            if x[field] is not None:
                expected.append((metric, x[field], x[kind]))
        if x["business_verified"]:
            expected.append(("business-success", True, "measured"))
        for metric, value, kind in expected:
            claim = dict(scenario=scenario["id"], capability=x["capability"],
                         metric=metric, value=value, kind=kind, data_scope=x["data_scope"])
            matches = [ev[i] for i in claims if ev[i].get("recovery_claim") == claim
                       and type(ev[i]["recovery_claim"]["value"]) is type(value)]
            if not matches or (kind == "measured" and not any(e["provenance"] == "measured" for e in matches)):
                raise ContractInputError("recovery claim lacks matching evidence")
