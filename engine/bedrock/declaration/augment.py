"""Cross-owner `augments:` descriptors and layout pattern merging."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path as FsPath
from typing import Any

from bedrock.declaration.error import LoadError
from bedrock.declaration.path import Path


@dataclass(frozen=True)
class Augment:
    """Captured `augments: <target>` payload awaiting merge onto an existing Entity."""

    target: Path
    data: dict[str, Any]
    source_file: str
    directory: FsPath
    owner_path: Path


def is_augment(data: Any) -> bool:
    """Return True when a parsed YAML mapping declares an `augments:` target."""
    return isinstance(data, dict) and "augments" in data


def parse_augment(
    data: dict[str, Any],
    source_file: str,
    directory: FsPath,
    owner_path: Path,
) -> Augment:
    """Validate an `augments:` mapping and return an Augment record with remaining fields."""
    raw_target = data.get("augments")
    if not isinstance(raw_target, str):
        raise LoadError("augments must name the target declaration path", file=source_file)
    try:
        target = Path.parse(raw_target)
    except LoadError as error:
        raise LoadError(error.message, file=source_file) from None
    payload = {key: val for key, val in data.items() if key != "augments"}
    return Augment(
        target=target,
        data=payload,
        source_file=source_file,
        directory=directory,
        owner_path=owner_path,
    )


def merge_layout_pattern(base_pattern: str, overlay_pattern: str, source_file: str) -> str:
    """Overlay two equal-width bit patterns where `_` acts as a don't-care wildcard."""
    if len(base_pattern) != len(overlay_pattern):
        raise LoadError(
            f"augmented layout width {len(overlay_pattern)} does not match base width {len(base_pattern)}",
            file=source_file,
        )
    merged: list[str] = []
    for base_ch, over_ch in zip(base_pattern, overlay_pattern, strict=True):
        if over_ch == "_":
            merged.append(base_ch)
        elif base_ch == "_":
            merged.append(over_ch)
        elif base_ch == over_ch:
            merged.append(base_ch)
        else:
            raise LoadError(
                f"augmented layout bit {over_ch!r} collides with existing bit {base_ch!r}",
                file=source_file,
            )
    return "".join(merged)
