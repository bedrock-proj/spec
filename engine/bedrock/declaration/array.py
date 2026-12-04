"""Array expansion (`array: {n: {start, end}}`) for collection elements."""

from __future__ import annotations

import itertools
import re
from typing import Any

from pydantic import ValidationError

from bedrock.declaration.error import LoadError
from bedrock.declaration.path import is_identifier
from bedrock.declaration.range import Range
from bedrock.declaration.source import validation_error

_WHOLE_EXPR_RE = re.compile(r"^\{([A-Za-z_][A-Za-z0-9_]*)(?:([+-])(\d+))?\}$")
_INLINE_EXPR_RE = re.compile(r"\{([A-Za-z_][A-Za-z0-9_]*)(?:([+-])(\d+))?\}")


def _eval_expr(var: str, op: str | None, offset_text: str | None, env: dict[str, int], source: str) -> int:
    if var not in env:
        raise LoadError(f"unknown array variable {var!r}", file=source)
    value = env[var]
    if op == "+":
        return value + int(offset_text or "0")
    if op == "-":
        return value - int(offset_text or "0")
    return value


def _substitute(node: Any, env: dict[str, int], source: str) -> Any:
    if isinstance(node, str):
        whole = _WHOLE_EXPR_RE.fullmatch(node)
        if whole is not None:
            return _eval_expr(whole.group(1), whole.group(2), whole.group(3), env, source)
        return _INLINE_EXPR_RE.sub(
            lambda m: str(_eval_expr(m.group(1), m.group(2), m.group(3), env, source)),
            node,
        )
    if isinstance(node, list):
        return [_substitute(item, env, source) for item in node]
    if isinstance(node, dict):
        return {key: _substitute(val, env, source) for key, val in node.items()}
    return node


def expand_array(data: Any, relative: str) -> list[dict[str, Any]]:
    """Expand `array:` variables on a YAML mapping into one mapping per combination."""
    if data is None:
        return [{}]
    if not isinstance(data, dict):
        raise LoadError("declaration file must contain a YAML mapping", file=relative)
    if "array" not in data:
        return [data]

    raw_axes = data["array"]
    if not isinstance(raw_axes, dict) or not raw_axes:
        raise LoadError("array must be a non-empty mapping of variable names to {start, end}", file=relative)

    axis_names: list[str] = []
    axis_ranges: list[range] = []
    for var_name, raw_range in raw_axes.items():
        if not isinstance(var_name, str) or not is_identifier(var_name):
            raise LoadError(f"invalid array variable name {var_name!r}", file=relative)
        try:
            parsed = Range.model_validate(raw_range)
        except ValidationError as error:
            raise validation_error(error, data, relative) from None
        axis_names.append(var_name)
        axis_ranges.append(parsed.expand())

    template = {key: val for key, val in data.items() if key != "array"}
    expanded: list[dict[str, Any]] = []
    for combo in itertools.product(*axis_ranges):
        env = dict(zip(axis_names, combo, strict=True))
        result = _substitute(template, env, relative)
        assert isinstance(result, dict)
        expanded.append(result)
    return expanded
