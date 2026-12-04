"""The field index of the appendix: every declaration with a field layout and its fields."""

from __future__ import annotations

from bedrock.bits.layout import LayoutMixin
from bedrock.entity import Entity
from bedrock.generator.document import Render
from bedrock.isa import IsaSpec
from bedrock.unit import Unit


def field_index(render: Render, base: Unit, spec: IsaSpec) -> str:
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
            _part_of(render, spec, owner, base, where),
            [f for _, f in owner.fields.labelled()],
        )
        for owner in sorted(owners, key=lambda owner: (owner.name.casefold(), owner.path))
    ]
    return render.template("field_index.tex.j2", rows=rows)


def _part_of(render: Render, spec: IsaSpec, owner: Entity, base: Unit, where: str) -> str | None:
    """A link to the nearest holder of owner with a file of its own, other than the base: the declaration that holds
    it, or the extension that declares it.
    """
    holder = spec.registry.parent(owner)
    while holder is not None:
        if holder.source_file and holder is not base:
            return render.reference(holder.path, None, where)
        holder = spec.registry.parent(holder)
    return None
