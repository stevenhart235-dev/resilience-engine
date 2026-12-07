# Approved MVP resilience pattern taxonomy

These are Stage 0 recommendations to implement in Stage 3. The S1.5 catalog only illustrates PAT-01; no recommendation engine exists.

| ID | Pattern |
|---|---|
| PAT-01 | Compute redundancy |
| PAT-02 | Availability-zone isolation |
| PAT-03 | Regional recovery |
| PAT-04 | Replication and backup |
| PAT-05 | Independent recovery dependencies |
| PAT-06 | Timeouts and deadlines |
| PAT-07 | Bounded retries and backoff |
| PAT-08 | Circuit breaker |
| PAT-09 | Bulkhead isolation |
| PAT-10 | Explicit graceful degradation |
| PAT-11 | Durable asynchronous outbox/processing |
| PAT-12 | Idempotency and reconciliation |

Every recommendation will state triggers, objectives, prerequisites, contraindications, confidence/evidence, cost/complexity/security tradeoffs and verification procedures. A pattern recommendation is never an automatic modification or a guarantee.