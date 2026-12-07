# Terminology

- **Reliability**: probability of correct operation over a specified time interval under stated assumptions.
- **Availability**: fraction of qualifying time or events during which a defined capability succeeds; do not mix measurement bases.
- **Recoverability**: ability to restore the declared business capability and data to objectives after a scenario.
- **RTO**: maximum acceptable elapsed time to restore the defined capability (not merely infrastructure failover).
- **RPO**: acceptable loss of durable data/transactions in a defined data population. A typical replication lag is not a maximum bound.
- **Failure domain**: shared event/exposure (host, AZ, region, identity, DNS, software release, configuration, external service, operations).
- **Required / sufficient alternative / optional**: logical success semantics; alternative also requires declared capacity, routing, and data consistency where material.
- **Unknown**: lack of knowledge, never a physical state or an inferred fallback.
- **Provider SLA**: contractual service target with terms/exclusions, not a component probability or observed business SLO.
- **Evidence**: declared, assumed, documented, measured or derived with provenance; missing evidence stays unknown.
- **Objective result**: satisfied_under_model, not_satisfied_under_model, indeterminate or not_applicable. Separate from operating state and methodological support.