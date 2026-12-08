"""Scenario-local logical states, not observed business recovery."""
from dataclasses import dataclass
from typing import Any

from .boolean import DependencyEvaluator, Truth
from .semantic import index, validate_bundle


@dataclass(frozen=True)
class Capability:
    state: str
    logical: Truth
    degraded_state: str | None = None
    declared_criteria: tuple[str, ...] = ()
    declared_availability_success: bool | None = None
    business_verified: bool = False
    capacity_verified: bool = False
    switching_verified: bool = False


@dataclass(frozen=True)
class ScenarioResult:
    candidate: str
    scenario: str
    failed_domains: tuple[str, ...]
    exposed_components: tuple[str, ...]
    local_states: dict[str, Truth]
    dependency_states: dict[str, Truth]
    capabilities: dict[str, Capability]


def evaluate_scenario(app: Any, objectives: Any, architecture: Any,
                      scenario: Any, catalog: Any) -> ScenarioResult:
    """Evaluate a validated bundle under declared scenario conditions.

    Unaffected components are nominally true in this hypothetical snapshot,
    not measured healthy. Domain exposure alone is unknown. Operation-specific
    dependencies require context and cannot be credited as proven successful.
    Capability labels describe the logical model, not observed business success.
    """
    validate_bundle(app, objectives, architecture, scenario, catalog)
    spec = architecture["spec"]
    conditions = scenario["spec"]
    components = index(spec["components"])
    domains = index(spec["failure_domains"])
    failed_domains = set(conditions["failed_domains"])
    for key in domains:
        parent = key
        while parent is not None:
            if parent in conditions["failed_domains"]:
                failed_domains.add(key)
                break
            parent = domains[parent].get("parent")
    exposed = {key for key, component in components.items()
               if failed_domains.intersection(component["domains"])}
    failed = set(conditions["failed_components"])
    unknown = set(conditions["unknown_components"]) | exposed
    local = {key: Truth.FALSE if key in failed else
             Truth.UNKNOWN if key in unknown else Truth.TRUE
             for key in sorted(components)}
    # An unspecified operation context cannot establish dependency sufficiency.
    effective = {key: Truth.UNKNOWN if state is Truth.TRUE and
                 components[key].get("operation_dependencies") else state
                 for key, state in local.items()}
    evaluator = DependencyEvaluator(components, effective)
    resolved = {key: evaluator.component(key) for key in sorted(components)}
    capabilities = {}
    for binding in sorted(spec["bindings"], key=lambda x: x["capability"]):
        logical = evaluator.expression(binding["required"])
        if logical is Truth.FALSE:
            result = Capability("unavailable", logical)
        elif logical is Truth.UNKNOWN:
            result = Capability("indeterminate", logical)
        else:
            optional = binding["optional"]
            unavailable = {key for key in optional if resolved[key] is Truth.FALSE}
            uncertain = {key for key in optional if resolved[key] is Truth.UNKNOWN}
            matches = [state for state in binding["degraded_states"]
                       if set(state["unavailable"]) == unavailable and unavailable]
            if uncertain or (unavailable and len(matches) != 1):
                result = Capability("indeterminate", logical)
            elif matches:
                state = matches[0]
                result = Capability("degraded", logical, state["id"],
                                    tuple(sorted(state["satisfied_criteria"])),
                                    state["availability_success"])
            else:
                result = Capability("operational", logical)
        capabilities[binding["capability"]] = result
    return ScenarioResult(architecture["id"], scenario["id"], tuple(sorted(failed_domains)),
                          tuple(sorted(exposed)), local, resolved, capabilities)
