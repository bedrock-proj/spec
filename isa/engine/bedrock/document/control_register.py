"""Control registers: the selector table (manual Table 3-7) and each register's format."""

from __future__ import annotations

from typing import Any

from bedrock.collection import Collection
from bedrock.control_register import ControlRegister
from bedrock.document.layout import render_layout
from bedrock.generator.document import Render


def selectors(render: Render, registers: Collection[Any, ControlRegister]) -> str:
    rows = sorted(registers, key=lambda register: register.selector)
    return render.template("selectors.tex.j2", registers=rows)


def formats(render: Render, registers: Collection[Any, ControlRegister]) -> str:
    """Each register in selector order: its description, prose and layout. Registers that share a format are one
    section, where the first of them comes: its members, and the format's diagram and fields once.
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
            layout = render_layout(render, title(shared.name), shared.layout, dict(shared.fields.labelled()))
        prose = [(member, render.prose(member)) for member in members]
        parts.append(
            render.template(
                "register_group.tex.j2",
                format=shared,
                title=title(shared.name),
                members=members,
                prose=prose,
                layout=layout,
            )
        )
    return "\n".join(parts)


def _register(render: Render, register: ControlRegister) -> str:
    layout = None
    if register.layout is not None:
        layout = render_layout(render, register.name, register.layout, dict(register.fields.labelled()))
    return render.template("register.tex.j2", register=register, prose=render.prose(register), layout=layout)


def title(name: str) -> str:
    """A name in words as a heading or caption shows it (segment register value: Segment Register Value)."""
    return " ".join(word[:1].upper() + word[1:] for word in name.split(" "))
