# Agent instructions

Read `docs/project-charter.md`, `docs/mvp-acceptance.md`, `docs/engineering-backlog.md`, and applicable ADRs before making changes.

## Boundaries
- Stage 1 only until a distinct Stage 2 authorization. Do not implement probability evaluation, Boolean evaluation, provider recovery evaluation, recommendations, architecture generation, provisioning, autonomous changes, or monitoring.
- S1.4 artifacts are **draft contracts**. Do not silently treat reviewed assumptions or synthetic fixtures as independently verified provider documentation.
- Keep structural validation, semantic validation, and evaluation separate; do not rebrand one as another.
- Preserve component identity across nested dependencies and expose unsupported mathematics rather than invent results.
- The 38 acceptance criteria in `docs/mvp-acceptance.md` remain binding.
- All provider-specific infrastructure facts belong to catalog data, not mathematical branches. Azure first; AWS representative fixture.
- No cloud credentials, network calls, DB, plugin loader, graph framework or mandatory AI dependency.

Make small, reversible changes; include tests and update relevant documentation. Never claim CI passed without checking its actual run.