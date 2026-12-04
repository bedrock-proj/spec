"""Resolution of `prose:` names to adjacent `.tex` files."""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass
from pathlib import Path

from bedrock.declaration.error import LoadError


@dataclass(frozen=True)
class ProseRef:
    """One resolved prose attachment beside a declaration file."""

    name: str
    file: Path


def resolve_prose(
    names: Sequence[str],
    directory: Path,
    source_file: str,
    decl_path: str | None = None,
) -> tuple[ProseRef, ...]:
    """Validate prose names and verify that `<directory>/<name>.tex` exists for each."""
    seen: set[str] = set()
    refs: list[ProseRef] = []
    for name in names:
        if not name or "/" in name or "\\" in name or ".." in name:
            raise LoadError(f"invalid prose name {name!r}", path=decl_path, file=source_file)
        if name in seen:
            raise LoadError(f"duplicate prose name {name!r}", path=decl_path, file=source_file)
        seen.add(name)
        target = directory / f"{name}.tex"
        if not target.is_file():
            raise LoadError(
                f"prose file {target.name!r} does not exist beside {source_file}",
                path=decl_path,
                file=source_file,
            )
        refs.append(ProseRef(name=name, file=target))
    return tuple(refs)
