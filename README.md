# Resilience Engine

A deterministic, objective-driven framework for designing and evaluating resilience across application and cloud infrastructure dependencies.

> **Status:** Stage 1 engineering foundation. S1.4 contracts are draft; quantitative reliability evaluation is **not implemented**.

The initial MVP is Azure-first, with an AWS validation fixture and provider-neutral modeling. It distinguishes provider infrastructure recovery from application and business-capability recovery. Nothing in this repository should be interpreted as an SLA guarantee, a measured SLO, or evidence of successful business recovery.

## Scope

- Offline/manual architecture input; structural and semantic validation are separate from evaluation.
- Explicit business capabilities, dependencies, failure domains, evidence and objectives.
- Exact arithmetic and supported reliability methods are Stage 2 implementation work.
- Provider-specific catalog validation and pattern recommendations follow in Stage 3.

No discovery, deployment, dashboard, monitoring, LLM, autonomous remediation or cloud credentials are required.

See [`ROADMAP.md`](ROADMAP.md), [`docs/project-charter.md`](docs/project-charter.md), [`docs/mvp-acceptance.md`](docs/mvp-acceptance.md) and [`docs/engineering-backlog.md`](docs/engineering-backlog.md). The approved 38 MVP criteria are preserved in the acceptance document.

## License

Apache License 2.0. See [`LICENSE`](LICENSE).
