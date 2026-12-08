"""Draft structural configuration input checks. Not reliability evaluation.

Structural validation is intentionally separated from future semantic resolution and
quantitative or deterministic reliability evaluation. No network or cloud access.
"""
from __future__ import annotations

import json
import re
from decimal import Decimal
from importlib.resources import files
from typing import Any

import yaml
from jsonschema import Draft202012Validator

MAX_DOCUMENT_BYTES = 1_000_000
MAX_NESTING_DEPTH = 64
KINDS = frozenset({
    "application", "objectives", "architecture", "scenario",
    "provider_catalog", "pattern_catalog", "evaluation_report", "evaluation_context",
})


class ContractInputError(ValueError):
    """Input cannot be parsed or structurally accepted."""


def _unique_mapping(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    mapping: dict[str, Any] = {}
    for key, value in pairs:
        if not isinstance(key, str) or key == "<<" or key in mapping:
            raise ContractInputError(f"invalid or duplicate mapping key: {key!r}")
        mapping[key] = value
    return mapping


class _StrictYamlLoader(yaml.SafeLoader):
    pass


_StrictYamlLoader.yaml_implicit_resolvers = {}
for _tag, _pattern, _first in (
    ("bool", r"^(true|false)$", "tf"),
    ("null", r"^null$", "n"),
    ("int", r"^-?(0|[1-9][0-9]*)$", "-0123456789"),
):
    _StrictYamlLoader.add_implicit_resolver(
        "tag:yaml.org,2002:" + _tag, re.compile(_pattern), list(_first)
    )
_StrictYamlLoader.add_constructor(
    "tag:yaml.org,2002:map",
    lambda loader, node: _unique_mapping(loader.construct_pairs(node, deep=True)),
)


def _reject_constant(value: str) -> None:
    raise ContractInputError(f"invalid JSON number: {value}")


def _check_depth(value: Any, depth: int = 0) -> None:
    if depth > MAX_NESTING_DEPTH:
        raise ContractInputError("nesting limit exceeded")
    if isinstance(value, dict):
        for key, item in value.items():
            if not isinstance(key, str):
                raise ContractInputError("non-string mapping key")
            _check_depth(item, depth + 1)
    elif isinstance(value, list):
        for item in value:
            _check_depth(item, depth + 1)
    elif isinstance(value, Decimal):
        raise ContractInputError("decimal quantities must be quoted strings")


def parse_document(content: str, fmt: str) -> Any:
    if len(content.encode("utf-8")) > MAX_DOCUMENT_BYTES:
        raise ContractInputError("document exceeds byte limit")
    if fmt not in ("json", "yaml"):
        raise ContractInputError("format must be JSON or YAML")
    if fmt == "json":
        depth, quoted, escaped = 0, False, False
        for char in content:
            if quoted:
                if escaped:
                    escaped = False
                elif char == "\\":
                    escaped = True
                elif char == '"':
                    quoted = False
            elif char == '"':
                quoted = True
            elif char in "[{":
                depth += 1
                if depth > MAX_NESTING_DEPTH:
                    raise ContractInputError("nesting limit exceeded")
            elif char in "]}":
                depth -= 1
        obj = json.loads(
            content, object_pairs_hook=_unique_mapping,
            parse_float=Decimal, parse_constant=_reject_constant,
        )
    else:
        from yaml.tokens import AliasToken, AnchorToken, ScalarToken, TagToken

        for token in yaml.scan(content):
            if isinstance(token, (AnchorToken, AliasToken, TagToken)):
                raise ContractInputError("YAML anchors, aliases and custom tags are unsupported")
            if isinstance(token, ScalarToken) and token.style is None:
                scalar = token.value
                if scalar == "<<" or (re.fullmatch(r"(?i)(true|false|null|[+-]?\d[\d_]*(?:e[+-]?\d+)?)", scalar) and not re.fullmatch(r"true|false|null|-?(0|[1-9][0-9]*)", scalar)) or re.fullmatch(
                    r"(?i)(yes|no|on|off|~|nan|infinity|[+-]?inf|\.nan|[+-]?\.inf|"
                    r"0[xob][0-9a-f]+|[0-9]+_[0-9_]+|0[0-9]+|"
                    r"[+-]?(?:[0-9]+\.[0-9]*|\.[0-9]+)(?:[eE][+-]?[0-9]+)?|"
                    r"[0-9]{4}-[0-9]{2}-[0-9]{2}(?:[Tt ].*)?)",
                    scalar,
                ):
                    raise ContractInputError(f"ambiguous YAML scalar: {scalar}")
        from yaml.events import (
            MappingEndEvent,
            MappingStartEvent,
            SequenceEndEvent,
            SequenceStartEvent,
        )

        depth = 0
        for event in yaml.parse(content):
            if isinstance(event, (MappingStartEvent, SequenceStartEvent)):
                depth += 1
                if depth > MAX_NESTING_DEPTH:
                    raise ContractInputError("nesting limit exceeded")
            elif isinstance(event, (MappingEndEvent, SequenceEndEvent)):
                depth -= 1
        obj = yaml.load(content, Loader=_StrictYamlLoader)
    _check_depth(obj)
    return obj


def structurally_validate(document: Any) -> None:
    if (not isinstance(document, dict) or not isinstance(document.get("kind"), str)
            or document["kind"] not in KINDS):
        raise ContractInputError("document must have a supported kind")
    kind = document["kind"]
    with (files("resilience_engine") / "schemas" / f"{kind}.json").open("r", encoding="utf-8") as handle:
        schema = json.load(handle)
    Draft202012Validator.check_schema(schema)
    validator = Draft202012Validator(schema)
    failures = sorted(validator.iter_errors(document), key=lambda error: str(list(error.path)))
    if failures:
        first = failures[0]
        raise ContractInputError(
            f"schema validation failed at /{'/'.join(str(p) for p in first.path)}: {first.message}"
        )
