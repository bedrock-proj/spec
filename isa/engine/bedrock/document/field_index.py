"""The field index of the appendix: every declaration with a field layout and its fields."""

from __future__ import annotations

from bedrock.bits.layout import LayoutMixin
from bedrock.entity import Entity
from bedrock.generator.document import Render
from bedrock.path import declaration_path, parent_path
from bedrock.unit import Unit


def field_index(render: Render, base: Unit) -> str:
    """Each declaration with fields, by name: a link to it, a link to the declaration or extension it is part of, if
    any, and its fields, each linked to its row of the field table.
    """
    where = f"{base.path} field_index"
    owners = [
        entity
        for entity in render.entities
        if isinstance(entity, LayoutMixin) and entity.layout is not None and any(entity.fields.labelled())
    ]
    rows = [
        (
            render.reference(owner.path, None, where),
            _part_of(render, owner, base, where),
            [f for _, f in owner.fields.labelled()],
        )
        for owner in sorted(owners, key=lambda owner: (owner.name.casefold(), owner.path))
    ]
    return render.template("field_index.tex.j2", rows=rows)


def _part_of(render: Render, owner: Entity, base: Unit, where: str) -> str | None:
    """A link to the nearest declaration above owner by path, other than the base: the declaration that holds it, or
    the extension that declares it.
    """
    path: str | None = owner.path
    while path is not None:
        # An element's nearest holder with a file of its own comes first, then each declaration above it.
        path = declaration_path(path) if declaration_path(path) != path else parent_path(path)
        if path is None:
            return None
        found = render.lookup(path)
        if found is not None and isinstance(found[0], Entity) and found[0] is not base:
            return render.reference(path, None, where)
    return None
