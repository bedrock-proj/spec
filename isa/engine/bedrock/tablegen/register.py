"""Registers, the register class of each group and the one-register classes of fixed register operands."""

from __future__ import annotations

from bedrock.isa import IsaSpec
from bedrock.register import Register
from bedrock.register.group import RegisterGroup
from bedrock.register.kind import RegisterKind
from bedrock.tablegen.td import Record, dag, identifier, string


def groups(spec: IsaSpec) -> list[RegisterGroup]:
    found: list[RegisterGroup] = []
    for unit in spec.units:
        for kind, content in unit.contents():
            if isinstance(kind, RegisterKind):
                found.extend(content)
    return found


def register_name(register: Register) -> str:
    return identifier(register.identity)


class Registers:
    """Every register of every group, and the classes that operands ask for."""

    def __init__(self, spec: IsaSpec) -> None:
        self.groups = groups(spec)
        self.records = [
            Record(register_name(register), [f"BedrockReg<{string(register.identity)}, {register.encoding or 0}>"])
            for group in self.groups
            for register in group.members
        ]
        self._types = {register.path: _type(group) for group in self.groups for register in group.members}
        # A field selects only a register that has an encoding; one without (CS) only a fixed operand names.
        self.records += [
            Record(
                self.group_class(group),
                [f"BedrockRegClass<[{_type(group)}], {dag('add', map(register_name, selectable))}>"],
            )
            for group in self.groups
            if (selectable := [register for register in group.members if register.encoding is not None])
        ]
        self._fixed: dict[str, Record] = {}

    @staticmethod
    def group_class(group: RegisterGroup) -> str:
        return identifier(group.identity) + "Regs"

    def fixed_class(self, register: Register) -> str:
        """The class with only this register, for an operand that the form fixes to it."""
        name = register_name(register) + "Fixed"
        if name not in self._fixed:
            self._fixed[name] = Record(
                name, [f"BedrockRegClass<[{self._types[register.path]}], (add {register_name(register)})>"]
            )
        return name

    def all_records(self) -> list[Record]:
        return self.records + list(self._fixed.values())


def _type(group: RegisterGroup) -> str:
    """The value type of a group's registers: an integer of the group's width, or untyped for a width that a unit's
    width rule gives (MAX_VLEN).
    """
    return f"i{group.width}" if isinstance(group.width, int) else "untyped"
