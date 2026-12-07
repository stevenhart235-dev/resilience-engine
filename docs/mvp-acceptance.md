# Approved Stage 0 MVP acceptance criteria — 38, immutable baseline

These 38 criteria were approved in S0.4 and remain binding. Stage 1 is a foundation only: **status is not evidence of implementation**. Their implementation gates appear in `docs/engineering-backlog.md` and `ROADMAP.md`.

## A: Interface and inputs

- **A01** — Manually declared application, objectives, architecture, and failure scenarios as configuration inputs.
- **A02** — Reject invalid inputs, duplicate identities, unresolved references, and unsupported dependency structures; distinguish unsupported quantitative evaluation from malformed config.
- **A03** — Operate locally without cloud credentials, network access, or an external runtime.
- **A04** — Lightweight CLI with validate, evaluate, compare interfaces.

## B: Capabilities and dependencies

- **B01** — Business capabilities have independent objectives and success criteria.
- **B02** — Use consistent model logic for infrastructure and application dependencies.
- **B03** — Represent required, optional, and sufficient redundant dependencies.
- **B04** — Require explicit success criteria and degraded operating states.
- **B05** — Never infer fallback behavior from unknown or missing information.

## C: Mathematics and logic

- **C01** — Calculate supported independent series and parallel probabilities correctly.
- **C02** — Preserve shared component identity in nested/overlapping expressions.
- **C03** — Require explicit applicable independence assumptions for probability multiplication.
- **C04** — Produce defensible probability bounds where supported dependence is unknown.
- **C05** — Decline unsupported quantitative claims rather than inventing probabilities.
- **C06** — Evaluate supported deterministic scenarios with Boolean/three-valued logic.
- **C07** — Calculate distinct time-based and occurrence-based error budgets.

## D: Failure, recovery and constraints

- **D01** — Represent component, zone, region, and nongeographic shared failure domains.
- **D02** — Distinguish infrastructure survival from application/business recovery.
- **D03** — Express scenario RTO/RPO results with declared evidence and assumptions.
- **D04** — Distinguish active redundancy, standby, replication and backup/reconstruction.
- **D05** — Keep typical/expected recovery durations separate from guaranteed maximum bounds.
- **D06** — Apply declared cost, performance, and security constraints; record unknowns.

## E: Provider modeling

- **E01** — Include three representative Azure architecture candidates.
- **E02** — Include AWS validation fixture before core contracts finalized.
- **E03** — Represent distinct provider behavior without provider-specific mathematical branches.
- **E04** — Keep provider contractual SLAs separate from modeled and measured outcomes.
- **E05** — Require validated prerequisites/evidence for provider-specific resilience claims.

## F: Recommendations

- **F01** — Recommend infrastructure and application resilience patterns.
- **F02** — Reference established implementation technologies when appropriate.
- **F03** — Explain triggers, objectives, prerequisites, contraindications and tradeoffs.
- **F04** — Provide verification suggestions; do not automatically modify infrastructure/applications.
- **F05** — Avoid implying recommendations guarantee objectives.

## G: Reports, evidence and independent operation

- **G01** — Produce reproducible deterministic human-readable and JSON reports.
- **G02** — Track declared, assumed, documented, measured and derived evidence.
- **G03** — Report unsupported, indeterminate and not-applicable conditions explicitly.
- **G04** — Automate mathematical and behavioral regression tests.
- **G05** — Provide independently reproducible reference commerce example.
- **G06** — Work without depending on any of the maintainer's other GitHub repositories.

**Count:** 4 + 5 + 7 + 6 + 5 + 5 + 6 = **38**. These are not waived by S1.4's conditional exit.
