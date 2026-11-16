"""Array members: one member declaration that a collection expands into numbered members."""

from __future__ import annotations

import re
from typing import Any

from pydantic import BaseModel, ConfigDict, ValidationError

from bedrock.errors import LoadError
from bedrock.value_set import ValueRange

INDEX = "{n}"
INDEX_TOKEN = re.compile(r"\{n(?:([+-])(\d+))?\}")


class ArraySpec(BaseModel):
    """array: {n: {start: 0, end: 15}}. {n} in the member's values, its name included, becomes each index.

    {n+K} and {n-K} become the index plus or minus K.
    """

    model_config = ConfigDict(extra="forbid")

    n: ValueRange


def _index_value(match: re.Match[str], index: int) -> int:
    offset = int(match.group(2) or 0)
    return index - offset if match.group(1) == "-" else index + offset


def _substitute(value: Any, index: int) -> Any:
    if isinstance(value, str):
        whole = INDEX_TOKEN.fullmatch(value)
        if whole:
            return _index_value(whole, index)
        return INDEX_TOKEN.sub(lambda match: str(_index_value(match, index)), value)
    if isinstance(value, list):
        return [_substitute(item, index) for item in value]
    if isinstance(value, dict):
        return {key: _substitute(item, index) for key, item in value.items()}
    return value


def expand_member(data: Any, where: str) -> list[Any]:
    """The declarations of one member file: the declaration itself, or one per index of its array."""
    if not isinstance(data, dict) or "array" not in data:
        return [data]
    try:
        spec = ArraySpec.model_validate(data["array"])
    except ValidationError as error:
        raise LoadError(f"{where}: {error}") from None
    name = data.get("name")
    if not isinstance(name, str) or not INDEX_TOKEN.search(name):
        raise LoadError(f"{where}: an array member's name needs {INDEX}")
    body = {key: value for key, value in data.items() if key != "array"}
    return [_substitute(body, index) for index in range(spec.n.start, spec.n.end + 1)]
