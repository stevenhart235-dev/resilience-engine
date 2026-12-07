# ADR 0014 — AWS fixture boundary

**Status:** Accepted (Stage 0); data illustrative

## Context
Stage 0 established the product's bounded design/research direction. Stage 1 authorizes only foundational implementation. The conditional S1.4 exit does **not** freeze incomplete contracts.

## Decision
Representative ECS/Fargate, RDS, ALB/Route53, SQS/S3, IAM/Secrets Manager; same logical commerce semantics, distinct provider behavior, not a full AWS catalog.

## Consequences and verification
Keep the MVP criteria unchanged, validate against the commerce and AWS reference fixtures, document unsupported behavior and unknowns, and update the relevant backlog items before implementation claims. Any semantics marked draft need review during S1.6 or the designated later stage.

## References
`docs/project-charter.md`, `docs/modeling-foundation.md`, `docs/engineering-backlog.md`, `docs/mvp-acceptance.md`.
