# Contributing

Contributions welcome for accurately scoped contract checks, tests, documentation, and later explicitly authorized work.

1. Discuss large changes in an issue; keep pull requests reviewable.
2. Respect `AGENTS.md` and current stage boundary. Stage 1 has no reliability evaluator.
3. Use Python 3.12+, type hints, pytest, Ruff and mypy as planned; add reproducible tests for contract changes.
4. Never add invented provider SLAs, implied independence, auto-cloud actions, secrets or customer data.
5. Update docs/ADRs for changes to semantics; schema version changes require explicit compatibility review.
6. Run: `python -m pip install -e '.[dev]'`, `python -m pytest -q`, `ruff check .`, `mypy src`.

Apache 2.0 applies to contributions. There is no CLA requirement at this stage.