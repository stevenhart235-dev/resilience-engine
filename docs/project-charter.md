# Project charter — approved Stage 0

## Purpose
A general-purpose open-source **resilience-engine**, not an Ordicor-branded system. Users manually declare business capability success, objectives, architecture candidates, failure domains, evidence, and scenarios. The engine will eventually provide deterministic feasibility analysis and explain tradeoffs between resilient application behavior and supporting infrastructure.

## Principles
1. Application/business recovery is not proved by infrastructure failover, provider SLA, or an HTTP health probe.
2. Business capabilities have independent success criteria, availability targets and recovery objectives; degraded operation must be explicitly declared.
3. Shared identities and nongeographic failure domains are modeled. Independence is never silently assumed.
4. Inapplicable math and unknown evidence result in **indeterminate** findings, not zero loss or guaranteed uptime.
5. Provider data is versioned, sourced and configuration-conditional; Azure first, AWS representative validation.
6. Recommendation rationales include prerequisites, contraindications, verification and costs; no auto-changes.
7. Local, offline, deterministic, inspectable CLI; architecture discovery, provider provisioning and cloud SDK are excluded.
8. Evaluation is bounded and conservative; no SLA/SLO compliance guarantee, no mandatory LLM or platform dependencies.

## Modes
- **Design**: manual candidates and what-if comparison; MVP.
- **Assess**: bounded optional experiments after the MVP.
- **Adapt**: research only, not authorized implementation.

## Commerce reference workload
| Capability | Availability objective | RTO | RPO |
| --- | --- | --- | --- |
| Browse catalog | 99.95% | 30 minutes | 1 hour |
| Submit order | 99.99% | 5 minutes | zero committed-order loss objective |
| Order history | 99.9% | 1 hour | 5 minutes |
| Recommendations | 99% | 4 hours | not applicable |

Order acceptance depends on the payment integration and durable data; browsing may tolerate an explicitly declared recommendations outage; no capability silently inherits another capability's success criteria.

## Explicit exclusions
General discovery, IaC apply, architecture generation/optimization, inventory, monitoring/alerting, automatic chaos injection, remediation, full multi-cloud catalog, live prices, Kubernetes control plane, dashboard/API/database, mandatory personal repositories and AI agent systems.

See `docs/mvp-acceptance.md` for the immutable Stage 0 acceptance baseline.