"""Canonical serialization for validated contract documents."""
import hashlib
import json
from typing import Any

from .contract_inputs import structurally_validate

UNORDERED = frozenset({
    "result.capability_states",
    "result.capability_states.*.evidence",
    "result.evidence",
    "result.evidence.*.inputs",
    "result.findings",
    "result.objective_results",
    "result.objective_results.*.evidence",
    "result.recommendations",
    "spec.alternatives",
    "spec.alternatives.*.branches",
    "spec.alternatives.*.evidence",
    "spec.occurrences",
    "spec.occurrences.*.success_criteria",
    "spec.occurrences.*.evidence",
    "spec.assumptions",
    "spec.assumptions.*.components",
    "spec.assumptions.*.evidence",
    "spec.bindings",
    "spec.bindings.*.degraded_states",
    "spec.bindings.*.degraded_states.*.satisfied_criteria",
    "spec.bindings.*.degraded_states.*.unavailable",
    "spec.bindings.*.optional",
    "spec.capabilities",
    "spec.capabilities.*.success_criteria",
    "spec.components",
    "spec.components.*.domains",
    "spec.components.*.evidence",
    "spec.components.*.operation_dependencies",
    "spec.components.*.operations",
    "spec.evidence",
    "spec.evidence.*.inputs",
    "spec.failed_components",
    "spec.failed_domains",
    "spec.failure_domains",
    "spec.objectives",
    "spec.objectives.*.success_criteria",
    "spec.patterns",
    "spec.patterns.*.contraindications",
    "spec.patterns.*.prerequisites",
    "spec.patterns.*.technologies",
    "spec.patterns.*.tradeoffs",
    "spec.patterns.*.triggers",
    "spec.profiles",
    "spec.profiles.*.application_requirements",
    "spec.profiles.*.evidence",
    "spec.profiles.*.failure_exposure",
    "spec.profiles.*.prerequisites",
    "spec.profiles.*.recovery_limitations",
    "spec.recovery_observations",
    "spec.recovery_observations.*.claims",
    "spec.recovery_observations.*.evidence",
    "spec.recovery_steps.*.evidence",
    "spec.unknown_components",
})
DECIMALS = frozenset({
    "result.objective_results.*.bounds.lower.decimal",
    "result.objective_results.*.bounds.upper.decimal",
    "result.objective_results.*.probability.decimal",
    "spec.components.*.probability",
    "spec.objectives.*.target_probability",
    "spec.objectives.*.target_value",
    "spec.profiles.*.sla.commitment",
})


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
        return sorted(items, key=serialize) if ".".join(path) in UNORDERED or (key in ("all_of", "any_of") and path[:2] in (("spec", "components"), ("spec", "bindings"))) else items
    if isinstance(value, str) and ".".join(path) in DECIMALS and "." in value:
        return value.rstrip("0").rstrip(".")
    return value


def fingerprint(document: Any) -> str:
    structurally_validate(document)
    content = {k: v for k, v in document.items() if k != "execution_metadata"}
    return "sha256:" + hashlib.sha256(serialize(normalize(content)).encode("utf-8")).hexdigest()
