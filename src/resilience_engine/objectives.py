"""Exact objective comparisons and scenario-scoped recovery assessment."""
from dataclasses import dataclass
from fractions import Fraction
from typing import Any

from .probability import Result, calculate
from .semantic import index, validate_bundle

SAT = "satisfied_under_model"
FAIL = "not_satisfied_under_model"
UNKNOWN = "indeterminate"


@dataclass(frozen=True)
class ObjectiveResult:
    status: str
    reason: str
    probability: Result | None = None
    budget: Fraction | None = None
    budget_unit: str | None = None
    recovery_seconds: int | None = None
    recovery_kind: str | None = None
    evidence: tuple[str, ...] = ()
    business_verified: bool = False


def error_budget(target: Fraction, population: int) -> Fraction:
    if not 0 <= target <= 1 or type(population) is not int or population < 0:
        raise ValueError("invalid error budget context")
    return (1 - target) * population


def compare_probability(result: Result, target: Fraction) -> str:
    if not 0 <= target <= 1:
        raise ValueError("invalid target")
    if result.probability is not None:
        return SAT if result.probability >= target else FAIL
    if result.bounds is not None:
        lo, hi = result.bounds
        if lo >= target:
            return SAT
        if hi < target:
            return FAIL
    return UNKNOWN


def recovery(objective: dict[str, Any], observations: list[dict[str, Any]]) -> ObjectiveResult:
    """Inputs must already have passed scenario-specific claim validation."""
    rto = objective["kind"] == "rto"
    candidates = [o for o in observations if o["capability"] == objective["capability"]
                  and (rto or o["data_scope"] == objective["data_scope"])]
    if len(candidates) != 1:
        return ObjectiveResult(UNKNOWN, "missing or ambiguous scoped recovery observation")
    obs = candidates[0]
    value = obs["duration_seconds" if rto else "data_loss_seconds"]
    kind = obs["duration_kind" if rto else "loss_kind"]
    verified = obs["business_verified"]
    status = UNKNOWN
    reason = "missing business verification or conclusive recovery evidence"
    if value is not None and (not rto or verified):
        if kind == "measured":
            status = SAT if value <= objective["target_seconds"] else FAIL
            reason = "scenario-specific measured observation; not a future guarantee"
        elif kind == "upper-bound" and value <= objective["target_seconds"]:
            status = SAT
            reason = "declared evidence-supported upper bound within target"
        else:
            reason = "estimate, typical value or nonconclusive upper bound"
    return ObjectiveResult(status, reason, recovery_seconds=value, recovery_kind=kind,
                           evidence=tuple(sorted(obs.get("claims", []))), business_verified=verified)


def evaluate_objectives(app: Any, objectives: Any, architecture: Any,
                        scenario: Any, catalog: Any) -> dict[str, ObjectiveResult]:
    validate_bundle(app, objectives, architecture, scenario, catalog)
    bindings = index(architecture["spec"]["bindings"], "capability")
    caps = index(app["spec"]["capabilities"])
    results = {}
    for obj in sorted(objectives["spec"]["objectives"], key=lambda x: x["id"]):
        kind = obj["kind"]
        if kind in ("rto", "rpo"):
            result = recovery(obj, scenario["spec"]["recovery_observations"])
        elif kind == "availability":
            target = Fraction(obj["target_probability"])
            time = obj["basis"] == "time"
            budget = error_budget(target, obj["window_seconds"]) if time else None
            # No schema field establishes an occurrence count or population binding.
            # Do not substitute elapsed seconds for occurrences.
            if not time or set(obj["success_criteria"]) != set(caps[obj["capability"]]["success_criteria"]):
                probability = Result(None, "unsupported occurrence population or partial success criteria")
            else:
                probability = calculate(architecture, bindings[obj["capability"]]["required"],
                                        measurement_basis=obj["basis"],
                                        window_seconds=obj["window_seconds"])
            # Logical component marginals alone do not establish business success.
            status = compare_probability(probability, target)
            if status == SAT:
                status = UNKNOWN
            result = ObjectiveResult(status, probability.reason or
                                     "logical model only; business success not established",
                                     probability, budget, "seconds" if time else None,
                                     evidence=probability.evidence)
        else:
            result = ObjectiveResult(UNKNOWN, "unsupported objective measurement")
        results[obj["id"]] = result
    return results
