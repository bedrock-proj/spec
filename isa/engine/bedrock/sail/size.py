"""The enum of a size set: a constructor for each size it encodes, with the size's bits and bytes and its encoding."""

from __future__ import annotations

from dataclasses import dataclass

from bedrock.sail.declaration.entity import identifier, lowercase
from bedrock.size import SizeDeclaration, SizeSet
from bedrock.specification import Isa
from bedrock.unit import Unit


@dataclass(frozen=True)
class SizeMember:
    constructor: str
    bits: int
    bytes: int
    encoding: int


@dataclass(frozen=True)
class SizeEnum:
    name: str
    width: int
    members: tuple[SizeMember, ...]


def type_name(size_set: SizeSet) -> str:
    """The name of the enum of `size_set`."""
    return lowercase(size_set.identity)


def _enum(size_set: SizeSet) -> SizeEnum:
    prefix = identifier(size_set.identity.upper())
    return SizeEnum(
        name=type_name(size_set),
        width=size_set.width,
        members=tuple(
            SizeMember(
                constructor=f"{prefix}_{identifier(row.size.target.identity.upper())}",
                bits=row.size.target.bits,
                bytes=row.size.target.bytes,
                encoding=row.value,
            )
            for row in size_set.rows
        ),
    )


def size_enums(isa: Isa, unit: Unit) -> tuple[SizeEnum, ...]:
    """The enum of each size set that `unit` declares."""
    return tuple(
        _enum(size_set)
        for declaration in isa.all(SizeDeclaration)
        if isa.unit_of(declaration) is unit
        for size_set in declaration.sets
    )
