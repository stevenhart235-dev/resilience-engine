# Analytical reference vectors and property invariants

These are approved **test specifications**, not reliability engine outputs.

## MATH-01–15
| Case | Grounded expectation |
|---|---|
| 01 | Three independent 0.999 series = 0.997002999 |
| 02 | Two independent 0.999 alternatives = 0.999999 |
| 03 | Two independent 0.999 APIs with shared independent 0.9995 DB = 0.9994990005 |
| 04 | Unknown-dependence alternatives, both 0.999, bounded [0.999,1] |
| 05 | Unknown-dependence required events, both 0.999, bounded [0.998,0.999] |
| 06 | Repeated required same component has same probability |
| 07 | Repeated alternative same component has same probability |
| 08 | Required false component dominates |
| 09 | Sufficient true alternative dominates |
| 10 | Unsupported overlap → decline quantitative evaluation |
| 11 | 30-day 99.99% time budget = 4.32 minutes |
| 12 | 1 million occurrences at 99.9% ⇒ budget of 1000 failed occurrences |
| 13 | Sequential 480-second recovery does not satisfy 300-second RTO |
| 14 | Unknown recovery point ⇒ indeterminate RPO |
| 15 | Exact result below target fails even if display rounds to target |

## PROP-01–15
1. Probability in [0,1].
2. Lower bound never exceeds upper.
3. Required series monotonicity.
4. Sufficient parallel monotonicity.
5. Permutation invariance of unordered, independent inputs.
6. Shared physical identity is never multiplied twice.
7. Supported logically equivalent expressions agree.
8. Independent results fall inside defensible dependence bounds.
9. Compare objectives before decimal display rounding.
10. Rounded bounds enclose exact values.
11. Renaming provider must not change provider-neutral mathematical results.
12. Normalized reports are deterministic with volatile metadata excluded.
13. Semantically equivalent YAML/JSON inputs agree.
14. False required input dominates unknown.
15. True sufficient alternative dominates unknown.

The Stage 1 fixture includes explanatory expected values and a few isolated Fraction assertions; production evaluator tests, full reference suite and Hypothesis execution remain gated to Stage 2 / S1.6 as appropriate.