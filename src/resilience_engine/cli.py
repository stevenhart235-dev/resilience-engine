"""Offline validation, evaluation and comparison."""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import yaml

from .contract_inputs import (
    MAX_DOCUMENT_BYTES,
    ContractInputError,
    parse_document,
    structurally_validate,
)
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
            groups = [docs] if args.command == "evaluate" else [docs[i:i+5] for i in range(0, len(docs), 5)]
            if args.command == "compare" and len(groups) < 2:
                raise ContractInputError("compare requires at least two five-document bundles")
            reports = []
            for group in groups:
                by_kind = {doc["kind"]: doc for doc in group}
                required = ("application", "objectives", "architecture", "scenario", "provider_catalog")
                if len(by_kind) != len(group) or not set(required) <= by_kind.keys() or by_kind.keys() - set(required) - {"pattern_catalog"}:
                    raise ContractInputError("evaluation requires one document of each required kind")
                reports.append(build_report(*(by_kind[k] for k in required), by_kind.get("pattern_catalog")))
            if args.command == "compare":
                reports.sort(key=lambda report: report["id"])
                conclusion = "No preferred candidate established; compare objective outcomes and evidence."
                print(json.dumps({"reports": reports, "conclusion": conclusion}, sort_keys=True)
                      if args.format == "json" else conclusion + "\n" + "\n\n".join(render_text(r) for r in reports))
            else:
                print(json.dumps(reports[0], sort_keys=True) if args.format == "json" else render_text(reports[0]))
            return 0
        except ContractInputError as error:
            print(f"SEM_ERROR: {error}", file=sys.stderr)
            return 4
    status = "structurally_valid"
    if len(docs) > 1:
        try:
            by_kind = {doc["kind"]: doc for doc in docs}
            required = {"application", "objectives", "architecture", "scenario", "provider_catalog"}
            optional = {"pattern_catalog", "evaluation_report"}
            if len(by_kind) != len(docs) or not required <= by_kind.keys() or by_kind.keys() - required - optional:
                raise ContractInputError("bundle requires one document of each required kind")
            validate_bundle(*(by_kind[k] for k in
                              ("application", "objectives", "architecture", "scenario", "provider_catalog")))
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
