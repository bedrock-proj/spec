"""One way a line writes an operand, what writing it needs to know of the form, and the places of registers and
addresses that the operand kinds (operand.py) and EA forms (ea.py) share.
"""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass
from functools import lru_cache
from types import MappingProxyType

from bedrock.register.group import RegisterGroup
from bedrock.register.width import WidthRule
from bedrock.statement.line import Hole, Part, Token
from bedrock.statement.value import Integers, Names

# The width of a displacement, of the distance to a relative target and of an address (Instruction Statements).


@dataclass(frozen=True)
class Writing:
    """One variant of a form at one operation size. bits gives each field and payload operand its bits; payload names
    the payload operands; allowed gives the bit patterns each of them holds (None: every one); size is the operation
    size in bits, None when the form has none.
    """

    bits: Mapping[str, int]
    payload: frozenset[str]
    allowed: Mapping[str, frozenset[int] | None]
    size: int | None
    where: str


@dataclass(frozen=True)
class EaWriting:
    """What an EA form needs of the operand that selects it: the operand's name, the bits of its value (the width
    rule when the implementation sets it) and the value that the scale of an index takes. The same writing
    gives the same ways for every operand of a profile, so the ways are made once.
    """

    owner: str
    width: int | WidthRule | None
    scale: Integers


@dataclass(frozen=True)
class Spelled:
    """One way a line writes an operand: its parts, the bytes it adds after the opcode space (payloads and extended
    descriptors) and the EA form and payload it chooses, if any.
    """

    parts: tuple[Part, ...]
    payload_bytes: int = 0
    choice: str = ""


def register_hole(
    group: RegisterGroup, allowed: frozenset[int] | None, owners: tuple[str, ...], per_value: int = 1
) -> Hole:
    """The registers of the group whose field value (encoding / per_value) allowed holds (None: every value), by name;
    a pair is named by the pair notation with its index in place of n.
    """
    names, registers = _registers(Same(group), allowed, per_value)
    return Hole(names, owners, registers)


@dataclass(frozen=True, eq=False)
class Same:
    """A key that is equal only to itself: a declaration that pydantic does not hash."""

    item: object

    def __hash__(self) -> int:
        return id(self.item)

    def __eq__(self, other: object) -> bool:
        return isinstance(other, Same) and other.item is self.item


@lru_cache(maxsize=1024)
def _registers(key: Same, allowed: frozenset[int] | None, per_value: int) -> tuple[Names, Mapping[str, frozenset[str]]]:
    group = key.item
    assert isinstance(group, RegisterGroup)
    members = [(member.name, member.encoding) for member in group.members if member.encoding is not None]
    registers: dict[str, frozenset[str]] = {}
    for name, encoding in members:
        index = encoding // per_value
        if encoding % per_value or (allowed is not None and index not in allowed):
            continue
        if per_value == 1:
            registers[name] = frozenset({name})
        else:
            notation = group.pair_notation
            assert notation is not None
            selected = frozenset(other for other, code in members if encoding <= code < encoding + per_value)
            registers[notation.replace("n", str(index))] = selected
    return Names(frozenset(registers)), MappingProxyType(registers)


def fixed_register_hole(name: str, owners: tuple[str, ...]) -> Hole:
    """A register that the form names: a place that takes only that name, so a field that can select the same
    register meets it.
    """
    return Hole(Names(frozenset({name})), owners, {name: frozenset({name})})


def address(
    segment: Hole | None,
    base: tuple[Part, ...] | None,
    index: tuple[Part, ...] | None,
    scale: Integers | None,
    displacement: Integers | None,
    owners: tuple[str, ...],
) -> list[tuple[Part, ...]]:
    """[segment:base + index * scale + displacement], with 0 for a missing base. A displacement that takes 0 may also
    be left out with its +; both writings are returned.
    """
    head: list[Part] = [Token("[")]
    if segment is not None:
        head += [segment, Token(":")]
    head += list(base) if base is not None else [Hole(Integers.point(0), owners)]
    if index is not None:
        head += [Token("+"), *index]
        if scale is not None:
            head += [Token("*"), Hole(scale, owners)]
    if displacement is None:
        return [(*head, Token("]"))]
    found = [(*head, Token("+"), Hole(displacement, owners), Token("]"))]
    if 0 in displacement:
        found.append((*head, Token("]")))
    return found
