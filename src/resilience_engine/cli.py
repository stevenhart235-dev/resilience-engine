"""Offline validation, evaluation and comparison."""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import yaml

from .comparison import compare_bundles, render_comparison
from .contract_inputs import (
    MAX_DOCUMENT_BYTES,
    ContractInputError,
    parse_document,
    structurally_validate,
)
from .evaluation_context import validate_context
from .report import build_report, render_text
from .report_contract import validate_report
from .semantic import validate_bundle


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="resilience-engine",
        description="Offline resilience evaluation",
    )
    commands = parser.add_subparsers(dest="command", required=True)
    validate = commands.add_parser("validate", help="Validate a single draft document")
    validate.add_argument("path", type=Path, nargs="+")
    validate.add_argument("--format", choices=("text", "json"), default="text")
    for command in ("evaluate", "compare"):
        pending = commands.add_parser(command, help="Evaluate validated offline inputs")
        pending.add_argument("path", type=Path, nargs="*")
        pending.add_argument("--format", choices=("text", "json"), default="text")
    args = parser.parse_args(argv)
    if not args.path:
        print("USAGE_ERROR: input documents required", file=sys.stderr)
        return 2
    docs = []
    try:
        for path in args.path:
            with path.open("rb") as handle:
                raw = handle.read(MAX_DOCUMENT_BYTES + 1)
            if len(raw) > MAX_DOCUMENT_BYTES:
                raise ContractInputError("document exceeds byte limit")
            suffix = path.suffix.lower()
            if suffix not in (".json", ".yaml", ".yml"):
                raise ContractInputError("use .json, .yaml or .yml")
            doc = parse_document(raw.decode("utf-8"), "json" if suffix == ".json" else "yaml")
            structurally_validate(doc)
            docs.append(doc)
    except OSError as error:
        print(f"IO_ERROR: {error}", file=sys.stderr)
        return 5
    except (ValueError, yaml.YAMLError, RecursionError) as error:
        print(f"PARSE_OR_SCHEMA_ERROR: {error}", file=sys.stderr)
        return 3
    if args.command != "validate":
        try:
            if args.command == "compare":
                base = [d for d in docs if d["kind"] != "evaluation_context"]
                contexts = [d for d in docs if d["kind"] == "evaluation_context"]
                if len(base) < 10 or len(base) % 5:
                    raise ContractInputError("compare requires complete five-document bundles")
                comparison = compare_bundles([base[i:i+5] for i in range(0, len(base), 5)], contexts)
                print(json.dumps(comparison, sort_keys=True) if args.format == "json" else render_comparison(comparison))
            else:
                by_kind = {doc["kind"]: doc for doc in docs}
                required_kinds = {"application", "objectives", "architecture", "scenario", "provider_catalog"}
                if len(by_kind) != len(docs) or not required_kinds <= by_kind.keys() or by_kind.keys() - required_kinds - {"pattern_catalog", "evaluation_context"}:
                    raise ContractInputError("evaluation requires one document of each required kind")
                report = build_report(by_kind["application"], by_kind["objectives"], by_kind["architecture"],
                                      by_kind["scenario"], by_kind["provider_catalog"], by_kind.get("pattern_catalog"),
                                      by_kind.get("evaluation_context"))
                print(json.dumps(report, sort_keys=True) if args.format == "json" else render_text(report))
            return 0
        except ContractInputError as error:
            print(f"SEM_ERROR: {error}", file=sys.stderr)
            return 4
    status = "structurally_valid"
    if len(docs) > 1:
        try:
            by_kind = {doc["kind"]: doc for doc in docs}
            required = {"application", "objectives", "architecture", "scenario", "provider_catalog"}
            optional = {"pattern_catalog", "evaluation_report", "evaluation_context"}
            if len(by_kind) != len(docs) or not required <= by_kind.keys() or by_kind.keys() - required - optional:
                raise ContractInputError("bundle requires one document of each required kind")
            validate_bundle(*(by_kind[k] for k in
                              ("application", "objectives", "architecture", "scenario", "provider_catalog")))
            validate_context(by_kind.get("evaluation_context"), by_kind["application"],
                             by_kind["objectives"], by_kind["architecture"])
            if "evaluation_report" in by_kind:
                if "pattern_catalog" not in by_kind:
                    raise ContractInputError("report validation requires pattern catalog")
                validate_report(*(by_kind[k] for k in
                                  ("evaluation_report", "application", "objectives", "scenario", "pattern_catalog")))
            status = "semantically_valid"
        except ContractInputError as error:
            print(f"SEM_ERROR: {error}", file=sys.stderr)
            return 4
    result = {"status": status, "document_id": docs[0]["id"], "kind": docs[0]["kind"]}
    if len(docs) > 1:
        result = {"status": status, "document_id": by_kind["architecture"]["id"], "kind": "bundle"}
    if args.format == "json":
        print(json.dumps(result, sort_keys=True))
    else:
        print(f"{status.upper()}: {result['kind']} {result['document_id']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
