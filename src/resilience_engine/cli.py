"""Stage 1 CLI. Unsupported evaluation is explicit and never silently simulated."""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from .contract_inputs import ContractInputError, parse_document, structurally_validate


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="resilience-engine",
        description="Offline resilience configuration foundation (no evaluator yet)",
    )
    commands = parser.add_subparsers(dest="command", required=True)
    validate = commands.add_parser("validate", help="Validate a single draft document")
    validate.add_argument("path", type=Path)
    validate.add_argument("--format", choices=("text", "json"), default="text")
    for command in ("evaluate", "compare"):
        pending = commands.add_parser(command, help="Reserved for the separately authorized evaluator")
        pending.add_argument("inputs", nargs="*")
    args = parser.parse_args(argv)
    if args.command != "validate":
        print("NOT_IMPLEMENTED: reliability evaluation is not authorized in Stage 1", file=sys.stderr)
        return 2
    try:
        content = args.path.read_text(encoding="utf-8")
        suffix = args.path.suffix.lower()
        if suffix not in (".json", ".yaml", ".yml"):
            raise ContractInputError("use .json, .yaml or .yml")
        doc = parse_document(content, "json" if suffix == ".json" else "yaml")
        structurally_validate(doc)
    except (OSError, ValueError, json.JSONDecodeError) as error:
        print(f"VALIDATION_ERROR: {error}", file=sys.stderr)
        return 3
    if args.format == "json":
        print(json.dumps({"status": "structurally_valid", "document_id": doc["id"], "kind": doc["kind"]}, sort_keys=True))
    else:
        print(f"STRUCTURALLY VALID: {doc['kind']} {doc['id']} (semantic checks pending)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
