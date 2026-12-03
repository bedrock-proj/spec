"""The base architecture and the extensions."""

from __future__ import annotations

from bedrock.generator.document import Render
from bedrock.isa import IsaSpec
from bedrock.unit import ExtensionUnit, Unit


def extensions(render: Render, base: Unit, spec: IsaSpec) -> str:
    """The base and each extension in unit order: its name, the units it depends on, its availability field and its
    description.
    """
    where = f"{base.path} extensions"
    rows = [
        (
            unit,
            [render.reference(depended.path, None, where) for depended in unit.depends],
            render.reference(unit.availability.path, None, where) if isinstance(unit, ExtensionUnit) else None,
        )
        for unit in spec.units
    ]
    return render.template("extensions.tex.j2", rows=rows)
