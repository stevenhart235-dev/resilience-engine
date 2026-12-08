"""Candidate comparison without promoting conditional results to business outcomes."""
from typing import Any

from .canonical import fingerprint, normalize
from .contract_inputs import ContractInputError
from .evaluation_context import validate_context
from .objectives import evaluate_objectives
from .report import build_report, render_text
from .semantic import validate_bundle

KINDS = ("application", "objectives", "architecture", "scenario", "provider_catalog")


def compare_bundles(groups: list[list[Any]], contexts: list[Any] | None = None) -> dict[str, Any]:
    if len(groups) < 2:
        raise ContractInputError("compare requires two or more bundles")
    bundles = []
    for group in groups:
        by_kind = {doc["kind"]: doc for doc in group}
        if len(group) != 5 or set(by_kind) != set(KINDS):
            raise ContractInputError("ambiguous or incomplete comparison bundle")
        bundle = tuple(by_kind[k] for k in KINDS)
        validate_bundle(*bundle)
        bundles.append(bundle)
    if len({b[2]["id"] for b in bundles}) != len(bundles):
        raise ContractInputError("duplicate comparison candidate identity")
    context_by_candidate: dict[str, Any] = {}
    for context in contexts or []:
        key = context["spec"]["architecture"]
        if key in context_by_candidate or key not in {b[2]["id"] for b in bundles}:
            raise ContractInputError("duplicate or unmatched comparison context")
        context_by_candidate[key] = context
    for app, objectives, architecture, scenario, catalog in bundles:
        validate_context(context_by_candidate.get(architecture["id"]), app, objectives, architecture)
    reports = []
    rows: dict[str, list[dict[str, Any]]] = {}
    for app, objectives, architecture, scenario, catalog in sorted(bundles, key=lambda b: b[2]["id"]):
        context = context_by_candidate.get(architecture['id'])
        report = build_report(app, objectives, architecture, scenario, catalog, context=context)
        reports.append(report)
        results = evaluate_objectives(app, objectives, architecture, scenario, catalog, context)
        definitions = {o["id"]: o for o in normalize(objectives)["spec"]["objectives"]}
        for item in report["result"]["objective_results"]:
            key = item["objective"]
            rows.setdefault(key, []).append({
                "candidate": architecture["id"], "report": report["id"],
                "definition": definitions[key], "application_fingerprint": fingerprint(app),
                "scenario": scenario["id"], "business_outcome": item["outcome"],
                "conditional_status": results[key].conditional_status,
                "method_status": item["method_status"], "explanation": item["explanation"],
                "evidence": item["evidence"]})
    aligned = []
    for key, entries in sorted(rows.items()):
        comparable = len(entries) == len(bundles) and all(
            e["definition"] == entries[0]["definition"] and
            e["application_fingerprint"] == entries[0]["application_fingerprint"] for e in entries)
        aligned.append({"objective": key, "comparable_definition": comparable,
                        "uncertainty": "Scenario conditions may differ; no cross-candidate superiority inferred."
                        if comparable else "Missing or incompatible objective definitions.",
                        "candidates": entries})
    return {"reports": reports, "objectives": aligned,
            "conclusion": "No preferred candidate established; compare objective outcomes and evidence."}


def render_comparison(comparison: dict[str, Any]) -> str:
    lines = [comparison["conclusion"]]
    for row in comparison["objectives"]:
        lines.append(f"{row['objective']}: {row['uncertainty']}")
        for entry in row["candidates"]:
            lines.append(f"  {entry['candidate']}: business={entry['business_outcome']}; "
                         f"conditional={entry['conditional_status']}; {entry['method_status']}")
    lines.extend(render_text(report) for report in comparison["reports"])
    return "\n".join(lines)
