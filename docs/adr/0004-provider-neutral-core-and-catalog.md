# ADR 0004 — Provider-neutral core and catalog

**Status:** Accepted (Stage 0)

## Context
Stage 0 established the product's bounded design/research direction. Stage 1 authorizes only foundational implementation. The conditional S1.4 exit does **not** freeze incomplete contracts.

## Decision
Provider behaviors are catalog data with scoped evidence. Azure-first with AWS fixture; no provider-specific branches in core mathematics.

## Consequences and verification
Keep the MVP criteria unchanged, validate against the commerce and AWS reference fixtures, document unsupported behavior and unknowns, and update the relevant backlog items before implementation claims. Any semantics marked draft need review during S1.6 or the designated later stage.

## References
`docs/project-charter.md`, `docs/modeling-foundation.md`, `docs/engineering-backlog.md`, `docs/mvp-acceptance.md`.
