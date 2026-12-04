"""YAML round-trip reading and ruamel `.lc` mapping for pydantic ValidationError."""

from __future__ import annotations

from collections.abc import Sequence
from pathlib import Path
from typing import Any

from pydantic import ValidationError
from ruamel.yaml import YAML
from ruamel.yaml.comments import CommentedMap, CommentedSeq
from ruamel.yaml.error import MarkedYAMLError, YAMLError

from bedrock.declaration.error import LoadError


def read_yaml(root: Path, relative: str) -> Any:
    """Read a YAML declaration file relative to root, preserving line/column metadata."""
    target = root / relative
    loader = YAML(typ="rt")
    try:
        with target.open("r", encoding="utf-8") as handle:
            return loader.load(handle)
    except MarkedYAMLError as error:
        mark = error.problem_mark or error.context_mark
        line = mark.line + 1 if mark is not None else None
        col = mark.column + 1 if mark is not None else None
        raise LoadError(str(error.problem or error), file=relative, line=line, col=col) from None
    except (OSError, YAMLError) as error:
        raise LoadError(str(error), file=relative) from None


def locate(data: Any, loc: Sequence[int | str]) -> tuple[int | None, int | None]:
    """Map a pydantic error `loc` tuple back to a 1-based `(line, col)` in ruamel round-trip data."""
    current = data
    last_line: int | None = None
    last_col: int | None = None

    if isinstance(current, (CommentedMap, CommentedSeq)) and hasattr(current, "lc"):
        lc = current.lc
        if getattr(lc, "line", None) is not None:
            last_line = int(lc.line) + 1
            last_col = int(lc.col) + 1 if getattr(lc, "col", None) is not None else None

    for part in loc:
        if isinstance(current, CommentedMap):
            if part not in current:
                break
            val_loc = current.lc.value(part)
            key_loc = current.lc.key(part)
            chosen = val_loc if val_loc is not None and val_loc[0] is not None else key_loc
            if chosen is not None and chosen[0] is not None:
                last_line = int(chosen[0]) + 1
                last_col = int(chosen[1]) + 1 if len(chosen) > 1 and chosen[1] is not None else None
            current = current[part]
        elif isinstance(current, CommentedSeq) and isinstance(part, int) and 0 <= part < len(current):
            item_loc = current.lc.item(part)
            if item_loc is not None and item_loc[0] is not None:
                last_line = int(item_loc[0]) + 1
                last_col = int(item_loc[1]) + 1 if len(item_loc) > 1 and item_loc[1] is not None else None
            current = current[part]
        elif isinstance(current, dict) and part in current:
            current = current[part]
        elif isinstance(current, list) and isinstance(part, int) and 0 <= part < len(current):
            current = current[part]
        else:
            break

    return last_line, last_col


def validation_error(
    error: ValidationError,
    data: Any,
    relative: str,
    path: str | None = None,
) -> LoadError:
    """Convert a pydantic ValidationError into a LoadError anchored at YAML line/column."""
    details = error.errors(include_url=False, include_context=False)
    line: int | None = None
    col: int | None = None
    lines: list[str] = []
    for index, item in enumerate(details):
        loc_tuple = item["loc"]
        err_line, err_col = locate(data, loc_tuple)
        if index == 0:
            line, col = err_line, err_col
        loc_text = ".".join(str(part) for part in loc_tuple)
        prefix = f"{loc_text}: " if loc_text else ""
        lines.append(f"{prefix}{item['msg']}")
    return LoadError("; ".join(lines), path=path, file=relative, line=line, col=col)
