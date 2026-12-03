"""One way a line writes an operand, what writing it needs to know of the form, and the places of registers and
addresses that the operand kinds (operand.py) and EA forms (ea.py) share.
"""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass
from functools import lru_cache
from types import MappingProxyType

from bedrock.bits import BitPattern
from bedrock.instruction.operand.mixin.addressing import Scale, ScaleGroup
from bedrock.register.group import RegisterGroup
from bedrock.register.width import WidthRule
from bedrock.statement.line import Destination, Hole, Part, ToEa, Token
from bedrock.statement.value import Integers, Names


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
    rule when the implementation sets it) and the scale of an index. The same writing gives the same ways for every
    operand of a profile, so the ways are made once.
    """

    owner: str
    width: int | WidthRule | None
    scale: Scale


@dataclass(frozen=True)
class EaEncoding:
    """The EA encoding that a way chooses for the EA operand owner: the EA form named form, the compact encoding with
    its size field set (the EXT escape before an extended form), the extended descriptor, and the payload of payload
    bits named payload_name (0 and None: no payload).
    """

    owner: str
    form: str
    compact: BitPattern
    descriptor: BitPattern | None = None
    payload: int = 0
    payload_name: str | None = None

    @property
    def bytes(self) -> int:
        """The bytes it adds after the opcode space: the descriptor and the payload."""
        return (self.descriptor.width if self.descriptor is not None else 0) // 8 + self.payload // 8

    def describe(self) -> str:
        """The EA form and its payload."""
        if self.payload_name is not None:
            return f"{self.form} {self.payload_name}"
        return f"{self.form} no displacement" if self.descriptor is not None else self.form


@dataclass(frozen=True)
class Spelled:
    """One way a line writes an operand: its parts and the EA encoding it chooses, if any."""

    parts: tuple[Part, ...]
    ea: EaEncoding | None = None


def register_hole(
    group: RegisterGroup,
    allowed: frozenset[int] | None,
    owners: tuple[str, ...],
    per_value: int = 1,
    into: Destination = None,
) -> Hole:
    """The registers of the group whose field value (encoding / per_value) allowed holds (None: every value), by name;
    a pair is named by the pair notation with its index in place of n.
    """
    names, registers, codes = _registers(Same(group), allowed, per_value)
    return Hole(names, owners, registers, into=into, codes=codes)


@dataclass(frozen=True, eq=False)
class Same:
    """A key that is equal only to itself: a declaration that pydantic does not hash."""

    item: object

    def __hash__(self) -> int:
        return id(self.item)

    def __eq__(self, other: object) -> bool:
        return isinstance(other, Same) and other.item is self.item


@lru_cache(maxsize=1024)
def _registers(
    key: Same, allowed: frozenset[int] | None, per_value: int
) -> tuple[Names, Mapping[str, frozenset[str]], Mapping[str, int]]:
    group = key.item
    assert isinstance(group, RegisterGroup)
    members = [(member.name, member.encoding) for member in group.members if member.encoding is not None]
    registers: dict[str, frozenset[str]] = {}
    codes: dict[str, int] = {}
    for name, encoding in members:
        index = encoding // per_value
        if encoding % per_value or (allowed is not None and index not in allowed):
            continue
        if per_value == 1:
            registers[name] = frozenset({name})
            codes[name] = index
        else:
            notation = group.pair_notation
            assert notation is not None
            selected = frozenset(other for other, code in members if encoding <= code < encoding + per_value)
            registers[notation.replace("n", str(index))] = selected
            codes[notation.replace("n", str(index))] = index
    return Names(frozenset(registers)), MappingProxyType(registers), MappingProxyType(codes)


def fixed_register_hole(name: str, owners: tuple[str, ...]) -> Hole:
    """A register that the form names: a place that takes only that name, so a field that can select the same
    register meets it.
    """
    return Hole(Names(frozenset({name})), owners, {name: frozenset({name})})


def scale_part(scale: Scale, owners: tuple[str, ...]) -> Part:
    """The scale of an index: an integer literal with its number of bytes, or the identifier of its register group
    (Instruction Statements section, U-285). Any other value is an error.
    """
    if isinstance(scale, ScaleGroup):
        return Token(scale.group.identity)
    return Hole(Integers.point(scale.bytes), owners, literal=True)


def address(
    segment: Hole | None,
    base: tuple[Part, ...] | None,
    index: tuple[Part, ...] | None,
    scale: Scale | None,
    displacement: Integers | None,
    owner: str,
) -> list[tuple[Part, ...]]:
    """[segment:base + index * scale + displacement] of the EA operand owner, with 0 for a missing base. A
    displacement that takes 0 may also be left out with its +; both writings are returned. The displacement goes into
    the EA payload.
    """
    owners = (owner,)
    head: list[Part] = [Token("[")]
    if segment is not None:
        head += [segment, Token(":")]
    head += list(base) if base is not None else [Hole(Integers.point(0), owners)]
    if index is not None:
        head += [Token("+"), *index]
        if scale is not None:
            head += [Token("*"), scale_part(scale, owners)]
    if displacement is None:
        return [(*head, Token("]"))]
    found = [(*head, Token("+"), Hole(displacement, owners, into=ToEa(owner)), Token("]"))]
    if 0 in displacement:
        found.append((*head, Token("]")))
    return found
