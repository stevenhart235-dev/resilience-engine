# Approved work tracking — no criteria relaxation

The S1.4 closure decision is **conditional**. These items are required before the indicated later gates; no item is silently marked complete.

## S1.6 foundation
- Harden strict YAML/JSON duplicate-key, ambiguous scalar and single-document handling; document size/depth, resource limits and structured diagnostics.
- Field-specific canonical serialization and normalized SHA-256 fingerprints with independent YAML/JSON equivalence test vectors and ordered recovery semantics.
- Schema major/minor supported-version policy, unknown fields, document IDs, and compatibility tests.
- Separate application/objective/architecture/scenario/provider/pattern/report contract integration and evidence-link tests.
- Ensure precise provider prerequisite and operation-dependency semantics in draft contracts.
- Property tests with Hypothesis installed and executed; Ruff/mypy, install/build and CI verified on supported Python.
- ADR implementation consistency review; validate stage-0 research, all 38 acceptance criteria, and AWS fixture without adding dependencies.
- Resolve review limitations: report-level exact fraction and bounds integration, provenance authenticity **not inferable from syntax**.

## Stage 2 — requires separate authorization
- Boolean and three-valued state evaluator; identity, shared dependencies and explicit degraded states.
- Supported independent series/parallel exact arithmetic; justified mutual independence, Fréchet limits, refusal for unsupported quantitative structures.
- Time and occurrence error budgets; exact-vs-rounded comparison.
- Recovery sequence, RTO/RPO and scenario/business-success differentiation; implemented objective state and deterministic reports.
- Production MATH-01–15 and PROP-01–15 suites against actual evaluator (current fixtures are reference expectations only).

## Stage 3 provider catalog and recommendations
- CAT-01–10 each validated service/catalog entry: authoritative source, revision, regional/config prerequisites, exposed domains, redundancy, replication, failover and app integration, SLA conditions, verified positive/negative examples.
- Azure services App Service, PostgreSQL Flexible, Front Door, Blob, Service Bus and supported identity/secrets; AWS illustrative ECS/Fargate, RDS, ALB/Route 53, SQS, S3, IAM, Secrets Manager.
- PAT-01–12 recommendation triggers, contraindications and verification.
- No fictional SLA or recovery guarantees; unknown claims remain unknown.

## Not blockers to core contracts
Verifying every provider SLA, live chaos experiments, full multi-cloud support, Dapr/OpenSLO/OTel/Prometheus integrations, OpenTofu execution and personalized repository connections.