"""Registers, the register class of each group and the one-register classes of fixed register operands."""

from __future__ import annotations

from bedrock.errors import LoadError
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
        for group in self.groups:
            if group.pair_notation is not None:
                self.records += _pairs(group)
        self._fixed: dict[str, Record] = {}

    @staticmethod
    def group_class(group: RegisterGroup) -> str:
        return identifier(group.identity) + "Regs"

    @staticmethod
    def pair_class(group: RegisterGroup) -> str:
        return identifier(group.identity) + "Pairs"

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


def _pairs(group: RegisterGroup) -> list[Record]:
    """The register pairs of the group: pair n holds the registers encoded 2n and 2n + 1, and its name is the pair
    notation with n in place of its last letter (PAIR3 for PAIRn); its sub-register indices are the first and the
    second half of a pair of the group's width.
    """
    notation = group.pair_notation
    assert notation is not None
    if not isinstance(group.width, int):
        raise LoadError(f"{group.path}: a register pair needs a register width in bits")
    by_encoding = {register.encoding: register for register in group.members if register.encoding is not None}
    first, second = f"{identifier(group.identity)}PairFirst", f"{identifier(group.identity)}PairSecond"
    records = [
        Record(first, [f"SubRegIndex<{group.width}>"]),
        Record(second, [f"SubRegIndex<{group.width}, {group.width}>"]),
    ]
    names = []
    for index in range(len(by_encoding) // 2):
        low, high = by_encoding.get(2 * index), by_encoding.get(2 * index + 1)
        if low is None or high is None:
            continue
        name = notation[:-1] + str(index)
        names.append(identifier(name))
        records.append(
            Record(
                identifier(name),
                [
                    f"BedrockPairReg<{string(name)}, {index}, [{register_name(low)}, {register_name(high)}], "
                    f"[{first}, {second}]>"
                ],
            )
        )
    records.append(Record(Registers.pair_class(group), [f"BedrockRegClass<[untyped], {dag('add', names)}>"]))
    return records


def _type(group: RegisterGroup) -> str:
    """The value type of a group's registers: an integer of the group's width, or untyped for a width that a unit's
    width rule gives (MAX_VLEN).
    """
    return f"i{group.width}" if isinstance(group.width, int) else "untyped"
