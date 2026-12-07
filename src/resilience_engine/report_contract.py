"""Validate supplied exact results; never calculate architecture reliability."""
from fractions import Fraction
from math import gcd
from typing import Any

from .contract_inputs import ContractInputError, structurally_validate
from .semantic import evidence_check, index, subset


def exact(q: dict[str, str], rounding: str = "nearest") -> Fraction:
    n, d = int(q["numerator"]), int(q["denominator"])
    if not 0 <= n <= d or d == 0 or gcd(n, d) != 1:
        raise ContractInputError("invalid canonical fraction")
    f = Fraction(n, d)
    scaled = f * 10**12
    lo = scaled.numerator // scaled.denominator
    hi = -(-scaled.numerator // scaled.denominator)
    expected = lo if rounding == "lower" else hi if rounding == "upper" else round(scaled)
    if Fraction(q["decimal"]) != Fraction(expected, 10**12):
        raise ContractInputError("incorrect probability display")
    return f


def validate_report(report: Any, app: Any, objectives: Any, scenario: Any, patterns: Any) -> None:
    for doc, kind in zip((report, app, objectives, scenario, patterns),
                         ("evaluation_report", "application", "objectives", "scenario", "pattern_catalog")):
        structurally_validate(doc)
        if doc["kind"] != kind:
            raise ContractInputError("unexpected document kind")
    if objectives["spec"]["application"] != app["id"]:
        raise ContractInputError("objective application mismatch")
    r = report["result"]
    ev = evidence_check(r["evidence"])
    states = index(r["capability_states"])
    obs = index(objectives["spec"]["objectives"])
    caps = index(app["spec"]["capabilities"])
    for x in states.values():
        subset([x["capability"]], caps)
        subset([x["scenario"]], [scenario["id"]])
        subset(x["evidence"], ev)
    for x in index(r["objective_results"]).values():
        subset([x["capability_state"]], states)
        subset([x["objective"]], obs)
        subset(x["evidence"], ev)
        o = obs[x["objective"]]
        if states[x["capability_state"]]["capability"] != o["capability"]:
            raise ContractInputError("objective capability mismatch")
        if x["method_status"] != "evaluated" and x["outcome"] != "indeterminate":
            raise ContractInputError("unsupported conclusion")
        if "probability" in x and "bounds" in x:
            raise ContractInputError("ambiguous probability result")
        if "probability" in x:
            lo = hi = exact(x["probability"])
        elif "bounds" in x:
            lo = exact(x["bounds"]["lower"], "lower")
            hi = exact(x["bounds"]["upper"], "upper")
        else:
            continue
        if lo > hi or o["kind"] != "availability" or x["method_status"] != "evaluated":
            raise ContractInputError("invalid probability result context")
        target = Fraction(o["target_probability"])
        expected = ("satisfied_under_model" if lo >= target else
                    "not_satisfied_under_model" if hi < target else "indeterminate")
        if x["outcome"] != expected:
            raise ContractInputError("objective conclusion inconsistent with exact result")
    for x in r["recommendations"]:
        subset([x["pattern"]], index(patterns["spec"]["patterns"]))
