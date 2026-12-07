"""Canonical serialization for validated contract documents."""
import hashlib
import json
from typing import Any

from .contract_inputs import structurally_validate

UNORDERED = frozenset({
    "components", "bindings", "failure_domains", "assumptions", "evidence", "profiles",
    "capabilities", "objectives", "capability_states", "objective_results", "patterns",
    "domains", "optional", "unavailable", "satisfied_criteria", "success_criteria",
    "failed_components", "failed_domains", "unknown_components", "all_of", "any_of",
    "inputs", "prerequisites", "operation_dependencies", "claims", "degraded_states",
    "operations", "failure_exposure", "application_requirements", "recovery_limitations",
    "recovery_observations", "findings", "recommendations", "triggers",
    "contraindications", "technologies", "tradeoffs",
})
DECIMALS = frozenset({"probability", "target_probability", "target_value", "decimal", "commitment"})


def serialize(value: Any) -> str:
    return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False, allow_nan=False)


def normalize(value: Any, key: str = "", path: tuple[str, ...] = ()) -> Any:
    if isinstance(value, dict):
        # Free-form configuration and metadata are not decimal-typed schema fields.
        if key in ("configuration", "metadata", "catalog_fingerprints"):
            return value
        return {k: normalize(v, k, (*path, k)) for k, v in value.items()}
    if isinstance(value, list):
        items = [normalize(v, path=(*path, "*")) for v in value]
        return sorted(items, key=serialize) if key in UNORDERED and path[:1] in (("spec",), ("result",)) else items
    if isinstance(value, str) and key in DECIMALS and path[:1] in (("spec",), ("result",)) and "." in value:
        return value.rstrip("0").rstrip(".")
    return value


def fingerprint(document: Any) -> str:
    structurally_validate(document)
    content = {k: v for k, v in document.items() if k != "execution_metadata"}
    return "sha256:" + hashlib.sha256(serialize(normalize(content)).encode("utf-8")).hexdigest()
