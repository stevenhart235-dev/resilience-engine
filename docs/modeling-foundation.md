# Modeling foundation — approved constraints

## Success semantics
Three-valued evaluation uses T, F, U. Required conjunct: F dominates U; sufficient alternative: T dominates U. Optional failure does **not** imply graceful degradation without explicit criteria. Model must preserve physical component identity across nested and overlapping expressions.

Only bounded `ref`, `all_of`, `any_of` expressions are intended. No arbitrary expression language, negation, k-of-n, simulation, dynamic gates or graph framework. Cycles in the supported success dependency form are invalid.

## Probabilities and intervals
Canonical probability input is a quoted finite decimal in [0, 1], no binary-float intermediate. Exact Fraction calculations are proposed for supported arithmetic; display is 12 decimal places half-even, with outward-rounded uncertainty bounds. Objective comparisons use exact values, not rounded text.

Under explicitly justified **mutual independence** and adequate capacity/routing:
- series: product of probabilities
- sufficient parallel alternatives: 1 − product of complement probabilities
- shared dependency D must appear exactly once, e.g. D AND (A OR B)

For unknown dependence of events A and B, bounds:
- AND: max(0, a+b−1) to min(a,b)
- OR: max(a,b) to min(1,a+b)

Do not compose arbitrary nested intervals or infer independence from provider/AZ labels. Unknown conditions can make quantitative calculation unsupported while the deterministic scenario still has useful state results.

## Recovery
A recovery sequence includes detect, decide, restore, route, verify where applicable. Recovery evidence must be scoped to scenario, capability, data population and business verification. Typical failover is not a guaranteed RTO; synchronous standby does not by itself prove RPO=0 for the business.

## MVP quantitative refusal
Decline unsupported overlap, unsupported k-of-n, missing mutual-independence assumptions, inadequate switching/capacity, incompatible availability bases, unsourced maximum durations, and missing business-success proof. Keep provider SLA, modeled availability, objectives and measurements separate.

No evaluator exists in Stage 1.