"""Deterministic reports using the approved contract."""
import hashlib
from fractions import Fraction
from typing import Any

from . import __version__
from .applicability import provider_findings
from .canonical import fingerprint, normalize, serialize
from .contract_inputs import structurally_validate
from .objectives import evaluate_objectives, evaluate_recovery_sequence
from .scenario import evaluate_scenario


def fraction_text(value: Fraction, rounding: str = "nearest") -> str:
    scaled = value * 10**12
    n = (scaled.numerator // scaled.denominator if rounding == "lower" else
         -(-scaled.numerator // scaled.denominator) if rounding == "upper" else round(scaled))
    return f"{value.numerator}/{value.denominator} (display {n // 10**12}.{n % 10**12:012d})"


def build_report(app: Any, objectives: Any, architecture: Any, scenario: Any,
                 catalog: Any, patterns: Any = None, context: Any = None) -> dict[str, Any]:
    app, objectives, architecture, scenario, catalog = (
        normalize(doc) for doc in (app, objectives, architecture, scenario, catalog))
    states = evaluate_scenario(app, objectives, architecture, scenario, catalog)
    results = evaluate_objectives(app, objectives, architecture, scenario, catalog, context)
    sequence = evaluate_recovery_sequence(app, objectives, architecture, scenario, catalog)
    inputs = [fingerprint(d) for d in (app, objectives, architecture, scenario)]
    if context is not None:
        inputs.append(fingerprint(context))
    digest = hashlib.sha256(serialize(inputs).encode()).hexdigest()
    catalogs = {catalog["id"]: fingerprint(catalog)}
    if patterns is not None:
        catalogs[patterns["id"]] = fingerprint(patterns)
    identity = hashlib.sha256(serialize([digest, catalogs, __version__]).encode()).hexdigest()
    evidence = [{k: v for k, v in e.items() if k in
                 ("id", "provenance", "description", "source", "inputs")}
                for e in architecture["spec"]["evidence"]]
    findings = [f"Candidate: {architecture['id']}",
                "Logical states are not verified capacity, switching or business recovery.",
                "Failed domains: " + ", ".join(states.failed_domains),
                "Exposed components: " + ", ".join(states.exposed_components)]
    findings.extend(provider_findings(architecture, catalog))
    if context is not None:
        findings.append("Supplementary context: " + serialize(normalize(context)))
    for key, value in states.local_states.items():
        findings.append(f"Component {key}: local={value.name}; dependencies={states.dependency_states[key].name}")
    findings.append(f"Declared recovery plan: {sequence.elapsed_seconds}s; {sequence.duration_kind}; not verified RTO")
    for i, (key, seconds, kind, restoration, refs) in enumerate(sequence.steps):
        findings.append(f"Recovery step {i+1:06d}: {key}; {seconds}s; {kind}; {restoration}; evidence={','.join(refs)}")
    capability_states = []
    ids = {}
    for i, (key, state) in enumerate(sorted(states.capabilities.items())):
        state_id = f"state-{i+1}"
        ids[key] = state_id
        capability_states.append({"id": state_id, "capability": key, "scenario": scenario["id"],
                                  "state": "unknown" if state.state == "indeterminate" else state.state,
                                  "evidence": [],
                                  "explanation": f"Logical={state.logical.name}; degradation={state.degraded_state}; "
                                  f"declared criteria={','.join(state.declared_criteria)}; "
                                  f"declared availability success={state.declared_availability_success}; "
                                  "capacity, switching and business recovery unverified."})
    objective_results = []
    for i, obj in enumerate(sorted(objectives["spec"]["objectives"], key=lambda o: o["id"])):
        result = results[obj["id"]]
        explanation = [result.reason]
        p = result.probability
        method = "evaluated" if result.status != "indeterminate" else "insufficient_evidence"
        if p is not None:
            if p.probability is not None:
                explanation.append("Conditional logical probability: " + fraction_text(p.probability))
            elif p.bounds is not None:
                explanation.append("Conditional logical bounds: " + fraction_text(p.bounds[0], "lower")
                                   + " to " + fraction_text(p.bounds[1], "upper"))
            else:
                method = "unsupported"
            explanation.append(f"Conditional comparison: {result.conditional_status}; business outcome unverified")
            explanation.append("Independence assumptions used: " + ", ".join(sorted(p.assumptions)))
        elif result.reason.startswith("unsupported"):
            method = "unsupported"
        if result.budget is not None:
            explanation.append(f"Exact error budget: {result.budget} {result.budget_unit}")
        if result.recovery_seconds is not None:
            explanation.append(f"Recovery observation: {result.recovery_seconds}s; {result.recovery_kind}; "
                               f"business verified={result.business_verified}")
        objective_results.append({"id": f"objective-{i+1}", "objective": obj["id"],
                                  "capability_state": ids[obj["capability"]], "outcome": result.status,
                                  "method_status": method, "evidence": sorted(result.evidence),
                                  "explanation": "; ".join(explanation)})
    report = {"schema_version": "1.0", "kind": "evaluation_report", "id": "report-" + identity,
              "result": {"engine_version": __version__, "input_fingerprint": "sha256:" + digest,
                         "catalog_fingerprints": catalogs, "evidence": evidence, "findings": findings,
                         "recommendations": [], "capability_states": capability_states,
                         "objective_results": objective_results}}
    structurally_validate(report)
    return normalize(report)


def render_text(report: dict[str, Any]) -> str:
    result = report["result"]
    lines = [f"Evaluation {report['id']}", f"Input: {result['input_fingerprint']}"]
    lines.extend(f"Catalog {key}: {value}" for key, value in sorted(result["catalog_fingerprints"].items()))
    lines.extend(result["findings"])
    for state in result["capability_states"]:
        lines.append(f"{state['capability']}: {state['state']} — {state['explanation']}")
    for obj in result["objective_results"]:
        lines.append(f"{obj['objective']}: {obj['outcome']} ({obj['method_status']}) — {obj['explanation']}")
        lines.append("Evidence: " + ", ".join(obj["evidence"]))
    for ev in result["evidence"]:
        lines.append(f"Evidence {ev['id']} ({ev['provenance']}): {ev['description']}")
    return "\n".join(lines)
