"""Exact objective comparisons and scenario-scoped recovery assessment."""
from dataclasses import dataclass
from fractions import Fraction
from typing import Any

from .evaluation_context import validate_context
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
    conditional_status: str | None = None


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
                        scenario: Any, catalog: Any, context: Any = None) -> dict[str, ObjectiveResult]:
    validate_bundle(app, objectives, architecture, scenario, catalog)
    alternatives, occurrences = validate_context(context, app, objectives, architecture)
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
            occurrence = occurrences.get(obj["id"])
            alternative = alternatives.get(obj["id"])
            budget = error_budget(target, obj["window_seconds"]) if time else (
                error_budget(target, occurrence["count"]) if occurrence is not None else None)
            # No schema field establishes an occurrence count or population binding.
            # Do not substitute elapsed seconds for occurrences.
            if (not time and occurrence is None) or set(obj["success_criteria"]) != set(caps[obj["capability"]]["success_criteria"]):
                probability = Result(None, "unsupported occurrence population or partial success criteria")
            else:
                probability = calculate(architecture, bindings[obj["capability"]]["required"],
                                        measurement_basis=obj["basis"],
                                        window_seconds=obj["window_seconds"],
                                        measurement_population=occurrence["population"] if occurrence else None,
                                        alternatives_verified=alternative is not None)
            # Logical component marginals alone do not establish business success.
            conditional = compare_probability(probability, target)
            status = UNKNOWN
            result = ObjectiveResult(status, probability.reason or
                                     "logical model only; business success not established",
                                     probability, budget, "seconds" if time else "occurrences" if occurrence else None,
                                     evidence=tuple(sorted(set(probability.evidence) | set(
                                         occurrence["evidence"] if occurrence else []) | set(
                                         alternative["evidence"] if alternative else []))), conditional_status=conditional)
        else:
            result = ObjectiveResult(UNKNOWN, "unsupported objective measurement")
        results[obj["id"]] = result
    return results

@dataclass(frozen=True)
class RecoverySequence:
    steps: tuple[tuple[str, int, str, str, tuple[str, ...]], ...]
    elapsed_seconds: int
    duration_kind: str
    business_verified: bool = False


def evaluate_recovery_sequence(app: Any, objectives: Any, architecture: Any,
                               scenario: Any, catalog: Any) -> RecoverySequence:
    """Declared sequential plan only; no capability-scoped RTO inferred."""
    validate_bundle(app, objectives, architecture, scenario, catalog)
    steps = tuple((s["id"], s["seconds"], s["duration_kind"], s["restoration"],
                   tuple(sorted(s["evidence"]))) for s in scenario["spec"]["recovery_steps"])
    kinds = {s[2] for s in steps}
    # Even homogeneous measured steps lack a scoped end-to-end recovery claim.
    kind = next(iter(kinds)) if len(kinds) == 1 else "mixed" if kinds else "unknown"
    return RecoverySequence(steps, sum(s[1] for s in steps), kind)
