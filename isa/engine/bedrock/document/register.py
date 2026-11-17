"""Registers that are not control registers: each group a unit declares or adds members to, its register table, and
the layouts and shared formats of its members.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Any

from bedrock.collection import Collection
from bedrock.document.layout import render_layout
from bedrock.format import Format
from bedrock.generator.document import Render
from bedrock.generator.latex import escape, label
from bedrock.isa import IsaSpec
from bedrock.register import Register
from bedrock.register.group import RegisterGroup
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
    """Every group the unit of registers declares, then every other group it adds members to, each with only the
    members this unit declares. A shared format is described at the first group whose members use it.
    """
    assert registers.path is not None, "a fragment path names only collections that have one"
    unit = registers.path.rsplit("/", 1)[0]
    declared = list(registers)
    added = [
        group
        for group in spec.registry
        if isinstance(group, RegisterGroup)
        and group not in declared
        and any(spec.registry.origin(member.path) == unit for member in group.members)
    ]
    described: set[str] = set()
    parts = []
    for group in [*declared, *added]:
        members = [member for member in group.members if spec.registry.origin(member.path) == unit]
        parts.append(_group(render, group, members, group in declared, described))
    return "\n".join(parts)


def _group(render: Render, group: RegisterGroup, members: list[Register], own: bool, described: set[str]) -> str:
    formats = []
    for member in members:
        if member.format is not None and member.format.path not in described:
            shared = member.format.get()
            described.add(shared.path)
            formats.append(_format(render, shared))
    layouts = [
        (member, render_layout(render, member.name, member.layout, dict(member.fields.labelled())))
        for member in members
        if member.format is None and member.layout is not None
    ]
    prose = [(member, render.prose(member)) for member in members if member.prose_files]
    rows = [(row, reset_text(row.registers[0].reset)) for row in _rows(members)]
    return render.template(
        "register_group.tex.j2",
        group=group,
        title=title(group.name),
        own=own,
        rows=rows,
        group_prose=render.prose(group) if own else [],
        formats=formats,
        layouts=layouts,
        prose=prose,
    )


def _format(render: Render, shared: Format) -> str:
    layout = None
    if shared.layout is not None:
        layout = render_layout(render, title(shared.name), shared.layout, dict(shared.fields.labelled()))
    return render.template(
        "register_format.tex.j2", format=shared, title=title(shared.name), layout=layout, prose=render.prose(shared)
    )


def _rows(members: list[Register]) -> list[Row]:
    rows: list[list[Register]] = []
    for member in members:
        if rows and _follows(rows[-1][-1], member):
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
    return f"\\texttt{{{value:#x}}}" if value > 9 else f"\\texttt{{{value}}}"


def title(name: str) -> str:
    """A name in words as a heading or caption shows it (general-purpose registers: General-Purpose Registers)."""
    return " ".join("-".join(part[:1].upper() + part[1:] for part in word.split("-")) for word in name.split(" "))
