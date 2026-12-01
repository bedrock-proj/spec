"""Registers that are not control registers: each group a unit declares or adds members to, its register table, and
the layouts and shared formats of its members.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Any

from bedrock.collection import Collection
from bedrock.document.layout import named, render_layout, title
from bedrock.format import Format
from bedrock.generator.document import Render
from bedrock.generator.latex import escape, label
from bedrock.isa import IsaSpec
from bedrock.register import Register
from bedrock.register.group import RegisterGroup
from bedrock.register.kind import REGISTERS
from bedrock.reset import Reset, ResetFrom, ResetValue

NUMBERED = re.compile(r"(\D+)(\d+)")


@dataclass(frozen=True)
class Row:
    """Registers that differ only by their number (R0 through R15) share one row of a register table."""

    registers: list[Register]

    @property
    def name(self) -> str:
        first, last = self.registers[0].name, self.registers[-1].name
        return first if len(self.registers) == 1 else f"{first}--{last}"

    @property
    def encoding(self) -> str:
        first, last = self.registers[0].encoding, self.registers[-1].encoding
        if first is None:
            return ""
        return str(first) if len(self.registers) == 1 else f"{first}--{last}"

    @property
    def description(self) -> str:
        first = self.registers[0]
        if len(self.registers) == 1:
            return first.description
        match = NUMBERED.fullmatch(first.name)
        assert match is not None
        number = match.group(2)
        return first.description.replace(number, "$n$", 1)


def groups(render: Render, registers: Collection[Any, RegisterGroup], spec: IsaSpec) -> str:
    """Every group of every unit, in unit order, with every member that any unit declares in it. A shared format is
    described at the first group whose members use it.
    """
    names = {unit.path: "" if unit is spec.base else unit.name for unit in spec.units}
    described: set[str] = set()
    parts = []
    for unit in spec.units:
        for group in unit.content(REGISTERS) or ():
            owners = {member.path: names[spec.registry.origin(member.path)] for member in group.members}
            owner = names[spec.registry.origin(group.path)] or None
            parts.append(_group(render, group, owner, owners if len(set(owners.values())) > 1 else {}, described))
    return "\n".join(parts)


def _group(render: Render, group: RegisterGroup, owner: str | None, owners: dict[str, str], described: set[str]) -> str:
    """A group: owner names the extension that declares it, and owners the unit of each member when the members come
    from more than one unit.
    """
    members = list(group.members)
    formats = []
    for member in members:
        if member.format is not None and member.format.path not in described:
            shared = member.format.get()
            described.add(shared.path)
            formats.append(_format(render, shared))
    layouts = [
        (member, render_layout(render, named(member, "Register"), member.layout, dict(member.fields.labelled())))
        for member in members
        if member.format is None and member.layout is not None
    ]
    prose = [(member, render.prose(member)) for member in members if member.prose_files]
    rows = [
        (row, reset_text(row.registers[0].reset), owners.get(row.registers[0].path, ""))
        for row in _rows(members, owners)
    ]
    return render.template(
        "register_group.tex.j2",
        group=group,
        title=title(group.name),
        owner=owner,
        mixed=bool(owners),
        rows=rows,
        group_prose=render.prose(group),
        formats=formats,
        layouts=layouts,
        prose=prose,
    )


def format_layout(render: Render, shared: Format) -> str:
    """A format's diagram and field table, anchored where they are drawn: in the register chapter for a format that
    registers use, or where prose calls them for a value that instructions produce.
    """
    assert shared.layout is not None
    return render_layout(render, named(shared, "Value"), shared.layout, dict(shared.fields.labelled()))


def _format(render: Render, shared: Format) -> str:
    return render.template(
        "register_format.tex.j2",
        format=shared,
        title=title(shared.name),
        layout=format_layout(render, shared),
        prose=render.prose(shared),
    )


def _rows(members: list[Register], owners: dict[str, str]) -> list[Row]:
    rows: list[list[Register]] = []
    for member in members:
        if rows and owners.get(rows[-1][-1].path) == owners.get(member.path) and _follows(rows[-1][-1], member):
            rows[-1].append(member)
        else:
            rows.append([member])
    return [Row(registers) for registers in rows]


def _follows(previous: Register, register: Register) -> bool:
    """register is the next of a numbered run that previous ends: the same prefix, the next number, the same
    description but for the number, reset and format, and the next encoding.
    """
    before, after = NUMBERED.fullmatch(previous.name), NUMBERED.fullmatch(register.name)
    if before is None or after is None or before.group(1) != after.group(1):
        return False
    if int(after.group(2)) != int(before.group(2)) + 1:
        return False
    if previous.layout is not None or register.layout is not None or previous.prose_files or register.prose_files:
        return False
    if previous.description.replace(before.group(2), "{n}", 1) != register.description.replace(
        after.group(2), "{n}", 1
    ):
        return False
    if previous.reset != register.reset:
        return False
    if (previous.format is None) != (register.format is None):
        return False
    if previous.format is not None and register.format is not None and previous.format.path != register.format.path:
        return False
    if previous.encoding is None or register.encoding is None:
        return previous.encoding is None and register.encoding is None
    return register.encoding == previous.encoding + 1


def reset_text(reset: Reset) -> str:
    """A reset as a register table cell: one value when warm and cold reset agree, both otherwise."""
    warm, cold = _reset_value(reset.warm), _reset_value(reset.cold)
    return warm if warm == cold else f"warm {warm}, cold {cold}"


def _reset_value(value: ResetValue) -> str:
    if isinstance(value, ResetFrom):
        source = value.source.get()
        return f"from \\BedrockLink{{{label(source.path)}}}{{\\texttt{{{escape(source.name)}}}}}"
    if value == "preserve":
        return "preserved"
    if value == "platform":
        return "platform value"
    if value == "implementation":
        return "implementation value"
    return f"\\texttt{{{value:#x}}}" if value > 9 else f"\\texttt{{{value}}}"
