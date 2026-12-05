"""The registers, register classes and register pairs of the register groups."""

from __future__ import annotations

from collections.abc import Iterable
from dataclasses import dataclass

from bedrock.declaration.error import LoadError
from bedrock.register import Register
from bedrock.register.group import RegisterGroup
from bedrock.specification import Isa
from bedrock.tablegen.declaration.entity import identifier


@dataclass(frozen=True)
class RegisterRecord:
    name: str
    identity: str
    encoding: int


@dataclass(frozen=True)
class RegisterClass:
    name: str
    value_type: str
    members: tuple[str, ...]


@dataclass(frozen=True)
class PairIndex:
    """The sub-register index of one half of a pair: the low half at bit 0, the high half at `offset`."""

    name: str
    bits: int
    offset: int | None


@dataclass(frozen=True)
class Pair:
    name: str
    identity: str
    encoding: int
    halves: tuple[str, str]
    indices: tuple[str, str]


@dataclass(frozen=True)
class Registers:
    registers: tuple[RegisterRecord, ...]
    classes: tuple[RegisterClass, ...]
    pair_indices: tuple[PairIndex, ...]
    pairs: tuple[Pair, ...]
    pair_classes: tuple[RegisterClass, ...]
    fixed_classes: tuple[RegisterClass, ...]
    pointer_class: str


def group_class(group: RegisterGroup) -> str:
    """The register class of the registers that a field of `group` selects."""
    return identifier(group.identity) + "Regs"


def pair_class(group: RegisterGroup) -> str:
    """The register class of the pairs that a pair field of `group` selects."""
    return identifier(group.identity) + "Pairs"


def fixed_class(register: Register) -> str:
    """The register class that holds `register` alone."""
    return identifier(register.identity) + "Fixed"


def _value_type(group: RegisterGroup) -> str:
    return "untyped" if group.bits is None else f"i{group.bits}"


def registers(isa: Isa, fixed: Iterable[Register], pointer: RegisterGroup) -> Registers:
    """The registers of `isa`, a class for each group, the pairs of each group that has pairs, a one-register class
    for each register in `fixed`, and `pointer` as the class of pointers.
    """
    groups = isa.all_register_groups()
    value_types = {member.path: _value_type(group) for group in groups for member in group.members}
    classes: list[RegisterClass] = []
    pair_indices: list[PairIndex] = []
    pairs: list[Pair] = []
    pair_classes: list[RegisterClass] = []
    for group in groups:
        selectable = tuple(identifier(member.identity) for member in group.members if member.encoding is not None)
        if selectable:
            classes.append(RegisterClass(group_class(group), _value_type(group), selectable))
        if group.pair_notation is None:
            continue
        if group.bits is None:
            raise LoadError(f"{group.path}: a register pair needs a register width in bits")
        low, high = f"{identifier(group.identity)}PairFirst", f"{identifier(group.identity)}PairSecond"
        pair_indices += [PairIndex(low, group.bits, None), PairIndex(high, group.bits, group.bits)]
        by_encoding = {member.encoding: member for member in group.members if member.encoding is not None}
        members: list[str] = []
        for index in range(len(by_encoding) // 2):
            first, second = by_encoding.get(2 * index), by_encoding.get(2 * index + 1)
            if first is None or second is None:
                continue
            spelled = group.pair_name(index)
            members.append(identifier(spelled))
            pairs.append(
                Pair(
                    name=identifier(spelled),
                    identity=spelled,
                    encoding=index,
                    halves=(identifier(first.identity), identifier(second.identity)),
                    indices=(low, high),
                )
            )
        pair_classes.append(RegisterClass(pair_class(group), "untyped", tuple(members)))
    return Registers(
        registers=tuple(
            RegisterRecord(identifier(member.identity), member.identity, member.encoding or 0)
            for group in groups
            for member in group.members
        ),
        classes=tuple(classes),
        pair_indices=tuple(pair_indices),
        pairs=tuple(pairs),
        pair_classes=tuple(pair_classes),
        fixed_classes=tuple(
            RegisterClass(fixed_class(register), value_types[register.path], (identifier(register.identity),))
            for register in fixed
        ),
        pointer_class=group_class(pointer),
    )
