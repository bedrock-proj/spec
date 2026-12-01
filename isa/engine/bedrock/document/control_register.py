"""Control registers: the selector table (manual Table 3-7) and each register's format."""

from __future__ import annotations

from typing import Any

from bedrock.collection import Collection
from bedrock.control_register import ControlRegister
from bedrock.document.layout import named, render_layout, title
from bedrock.document.register import reset_text
from bedrock.generator.document import Render

ACCESS_TEXT = {"read_write": "read/write", "read_only": "read-only"}


def selectors(render: Render, registers: Collection[Any, ControlRegister]) -> str:
    """Each register in selector order with its access and its reset values."""
    ordered = sorted(registers, key=lambda register: register.selector)
    rows = [(register, ACCESS_TEXT[register.access], reset_text(register.reset)) for register in ordered]
    return render.template("selectors.tex.j2", rows=rows)


def formats(render: Render, registers: Collection[Any, ControlRegister]) -> str:
    """Each register in selector order: its description, prose and layout. Registers that share a format are one
    section, where the first of them comes: its members, the format's diagram and fields once, linking to where the
    register chapter describes the format, and the format's prose for its control registers.
    """
    ordered = sorted(registers, key=lambda register: register.selector)
    parts = []
    shown: set[str] = set()
    for register in ordered:
        if register.format is None:
            parts.append(_register(render, register))
            continue
        shared = register.format.get()
        if shared.path in shown:
            continue
        shown.add(shared.path)
        members = [member for member in ordered if member.format is not None and member.format.path == shared.path]
        layout = None
        if shared.layout is not None:
            layout = render_layout(
                render, named(shared, "Value"), shared.layout, dict(shared.fields.labelled()), anchored=False
            )
        prose = [(member, render.prose(member)) for member in members]
        shared_prose = render.prose(shared, "control_register_prose")
        parts.append(
            render.template(
                "control_register_format.tex.j2",
                format=shared,
                title=title(shared.name),
                members=members,
                shared_prose=shared_prose,
                prose=prose,
                layout=layout,
            )
        )
    return "\n".join(parts)


def _register(render: Render, register: ControlRegister) -> str:
    layout = None
    if register.layout is not None:
        layout = render_layout(
            render, named(register, "Control Register"), register.layout, dict(register.fields.labelled())
        )
    return render.template("register.tex.j2", register=register, prose=render.prose(register), layout=layout)
