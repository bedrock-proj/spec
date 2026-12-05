"""The registers of the register groups, and the read and write of a register that an operand field selects from an
encoded group (U-012). A write calls the group's hand-written `written_<GROUP>` when the Sail beside the group
declaration has one.
"""

from __future__ import annotations

from dataclasses import dataclass

from bedrock.register import Register
from bedrock.register.group import RegisterGroup
from bedrock.register.width import WidthRule
from bedrock.sail.declaration.entity import declared_beside, identifier, lowercase
from bedrock.sail.register import RegisterSail
from bedrock.specification import Isa
from bedrock.unit import Unit


@dataclass(frozen=True)
class Selected:
    """The register `name` that the selector value `encoding` selects."""

    encoding: int
    name: str


@dataclass(frozen=True)
class SelectedPair:
    """The pair that the selector value `index` selects: `low` holds its low half and `high` its high half."""

    index: int
    low: str
    high: str


@dataclass(frozen=True)
class PairAccess:
    width: int
    index_width: int
    index_msb: int
    low_msb: int
    high_msb: int
    high_lsb: int
    pairs: tuple[SelectedPair, ...]


@dataclass(frozen=True)
class GroupAccess:
    name: str
    index_type: str
    index_constructor: str
    index_width: int
    width: int | None
    rule: WidthRule | None
    written: str | None
    registers: tuple[Selected, ...]
    pair: PairAccess | None


def registers(isa: Isa, unit: Unit) -> tuple[tuple[RegisterSail, Register], ...]:
    """The register of each group member that `unit` declares, with its declaration, including the members that
    `unit` adds to another unit's group (U-089).
    """
    return tuple(
        (RegisterSail(identifier(member.identity), group.bits, group.rule), member)
        for group in isa.all_register_groups()
        for member in group.members
        if isa.unit_of(member) is unit
    )


def _pair(group: RegisterGroup, selected: dict[int, str], index_width: int) -> PairAccess | None:
    if group.pair_notation is None or group.bits is None:
        return None
    pairs: list[SelectedPair] = []
    for index in range(len(selected) // 2):
        low, high = selected.get(2 * index), selected.get(2 * index + 1)
        if low is not None and high is not None:
            pairs.append(SelectedPair(index, low, high))
    return PairAccess(
        width=2 * group.bits,
        index_width=max(1, index_width - 1),
        index_msb=index_width - 1,
        low_msb=group.bits - 1,
        high_msb=2 * group.bits - 1,
        high_lsb=group.bits,
        pairs=tuple(pairs),
    )


def _access(isa: Isa, unit: Unit, group: RegisterGroup) -> GroupAccess:
    selected = {
        member.encoding: identifier(member.identity)
        for member in group.members
        if member.encoding is not None and isa.unit_of(member) is unit
    }
    index_width = max(1, max(selected).bit_length()) if selected else 1
    name = lowercase(group.identity)
    return GroupAccess(
        name=name,
        index_type=f"{name}_index",
        index_constructor=f"{identifier(group.identity.capitalize())}_index",
        index_width=index_width,
        width=group.bits,
        rule=group.rule,
        written=None if declared_beside(isa, group) is None else f"written_{identifier(group.identity.upper())}",
        registers=tuple(Selected(encoding, register) for encoding, register in selected.items()),
        pair=_pair(group, selected, index_width),
    )


def accesses(isa: Isa, unit: Unit) -> tuple[GroupAccess, ...]:
    """The read and write of each encoded group that `unit` declares."""
    return tuple(
        _access(isa, unit, group) for group in isa.all_register_groups() if group.encoded and isa.unit_of(group) is unit
    )
