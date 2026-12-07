# Stage 1 CLI input assembly

Single file: `resilience-engine validate FILE` checks parsing and structure only.

Bundle: pass exactly one application, objectives, architecture, scenario and provider catalog document, in any order. Optionally pass a pattern catalog and evaluation report (a report requires the pattern catalog). Each document is a separate JSON or YAML file. Example:

```sh
resilience-engine validate tests/fixtures/application.json tests/fixtures/objectives.json tests/fixtures/azure-architecture.json tests/fixtures/azure-scenario.json tests/fixtures/azure-catalog.json --format json
```

Exit 0 means the requested validation completed; 2 usage or unavailable evaluator; 3 parse/schema; 4 semantic; 5 file I/O. Diagnostics go to stderr. Reads are bounded to 1,000,001 bytes, with documents exceeding 1,000,000 bytes rejected. No remote inputs or evaluator. This assembly convention resolves the previously unspecified CLI syntax without adding a new document kind.
