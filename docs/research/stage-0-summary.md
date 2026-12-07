# Stage 0 approved research — traceable summary

S0.1: bounded three-valued logic, series/parallel reliability block models, identity-aware shared dependencies, elementary Fréchet bounds, scenarios, evidence/provenance and quantitative refusal. Workload: browse/order/history/recommendations, distinct success criteria and recovery objectives. Sample: two independent 99.9% APIs with shared independent 99.95% database yield 99.94990005% modeled availability. Different metric bases are never equated.

S0.2: Azure-first service behavior and AWS validation: App Service zone redundancy conditional on configuration/scale; ECS Fargate AZ placement/capacity; PostgreSQL Flexible/RDS standby semantics and app reconnection; Blob/S3 distinct regional and cross-region replication; Service Bus metadata-only vs message recovery; SQS independent queues; Front Door probe/routing vs Route 53 DNS behavior; managed identity/IAM and secrets remain recovery dependencies. Provider-native failover alone does not prove business recovery. Every catalog entry requires documented regional/configuration prerequisites and evidence.

S0.3: OpenSLO semantic compatibility only; Dapr/Polly/Resilience4j as recommended implementation technologies; OTel/Prometheus optional future evidence integration; Toxiproxy / Azure Chaos Studio / AWS FIS only future authorized experiments; OpenTofu future sanitized plan integration (no mandatory parser, plan/apply or cloud dependency).

S0.4: CLI validate/evaluate/compare goals, manual architectures and scenarios, least-complex-adequate comparison subject to declared constraints, 12 recommendation patterns and 38 criteria. No uniqueness claims over AWS Resilience Hub, Filibuster, Gremlin, MOLLY or other known reliability tools. Evaluator not built in Stage 1.

Related personal repositories were reviewed for overlap, but no dependency on any is permitted.