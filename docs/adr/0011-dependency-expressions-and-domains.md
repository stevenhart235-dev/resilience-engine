# ADR 0011 — Dependency expressions and domains

**Status:** Draft contract (S1.4 conditional exit)

## Context
Stage 0 established the product's bounded design/research direction. Stage 1 authorizes only foundational implementation. The conditional S1.4 exit does **not** freeze incomplete contracts.

## Decision
Bounded ref/all_of/any_of, stable identity, no cycles, explicit domains and fallback/degradation; preserve order only where semantically meaningful.

## Consequences and verification
Keep the MVP criteria unchanged, validate against the commerce and AWS reference fixtures, document unsupported behavior and unknowns, and update the relevant backlog items before implementation claims. Any semantics marked draft need review during S1.6 or the designated later stage.

## References
`docs/project-charter.md`, `docs/modeling-foundation.md`, `docs/engineering-backlog.md`, `docs/mvp-acceptance.md`.
