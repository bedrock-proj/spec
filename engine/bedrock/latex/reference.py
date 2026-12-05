"""Resolution and `declaration.sty` formatting for `\\BedrockRef` citations (D2, D8, U-211)."""

from __future__ import annotations

import re
from collections.abc import Mapping
from collections.abc import Set as AbstractSet
from dataclasses import dataclass

from markupsafe import Markup

from bedrock.declaration.entity import Entity
from bedrock.declaration.error import LoadError
from bedrock.declaration.path import Path
from bedrock.latex.anchor import anchor
from bedrock.latex.environment import escape_text

REF_RE = re.compile(r"\\BedrockRef(?:\[([^\]]*)\])?\{([^{}]*)\}")


@dataclass(frozen=True)
class ResolvedReference:
    """Resolved reference target values passed to `declaration.sty` macros."""

    anchor: str
    label: str
    architectural: bool
    linked: bool
    raw_label: bool = False


def _owner_path(path: Path) -> Path | None:
    if path.fragment is not None:
        if "." in path.fragment:
            parent_fragment = path.fragment.rsplit(".", 1)[0]
            return Path(segments=path.segments, fragment=parent_fragment)
        return path.parent
    return None


def resolve_reference(
    raw_path: str,
    entities: Mapping[Path, Entity],
    *,
    anchored: AbstractSet[Path],
    prose_owner: Entity | None = None,
    shown: str | None = None,
    where: str = "<prose>",
) -> ResolvedReference:
    """Resolve `raw_path` to anchor, prefix-aware display label, architectural flag, and link presence."""
    try:
        parsed = Path.parse(raw_path)
    except LoadError as error:
        raise LoadError(f"{where}: {error.message}", path=raw_path) from None

    entity = entities.get(parsed)
    if entity is None:
        raise LoadError(f"{where}: \\BedrockRef names {raw_path}, which no declaration has", path=raw_path)

    target_anchor = anchor(entity.path)
    linked = entity.path in anchored
    if shown is not None:
        return ResolvedReference(
            anchor=target_anchor,
            label=shown,
            architectural=False,
            linked=linked,
            raw_label=True,
        )

    owner_p = _owner_path(entity.path)
    owner = entities.get(owner_p) if owner_p is not None else None
    in_own_prose = owner is not None and owner is prose_owner
    if owner is not None and owner.is_architectural_name and not in_own_prose:
        label = f"{owner.display_name}.{entity.display_name}"
    else:
        label = entity.display_name

    return ResolvedReference(
        anchor=target_anchor,
        label=label,
        architectural=entity.is_architectural_name,
        linked=linked,
        raw_label=False,
    )


def format_reference(ref: ResolvedReference) -> Markup:
    """Render a resolved reference with `declaration.sty` semantic macros."""
    text = ref.label if ref.raw_label else str(escape_text(ref.label))
    if ref.linked and ref.architectural:
        return Markup(f"\\BedrockDeclCodeLink{{{ref.anchor}}}{{{text}}}")
    if ref.linked:
        return Markup(f"\\BedrockDeclLink{{{ref.anchor}}}{{{text}}}")
    if ref.architectural:
        return Markup(f"\\BedrockDeclCode{{{text}}}")
    return Markup(text)
