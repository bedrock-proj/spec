"""The lines an encoding takes: a mnemonic spelling, then tokens and places in a fixed shape, each place with the
values it takes. A union of such boxes is every line of an encoding.
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from dataclasses import dataclass, field, replace

from bedrock.statement.value import Integers, Values

# The tokens that a line writes with a space on each side, and the token that a space follows.
SPACED = frozenset({"+", "*"})
SEPARATOR = ","
# The shape of the place of an expression.
EXPRESSION = f"<{Integers.__name__}>"


@dataclass(frozen=True)
class Token:
    """Characters that the line writes as they are: [ ] + * : ++ -- ( ) , or a fixed name."""

    text: str


@dataclass(frozen=True)
class ToOperand:
    """The value of the place is the value of the form's operand name, in its field or its payload."""

    name: str


@dataclass(frozen=True)
class ToEa:
    """The value of the place goes into the EA encoding that the way chooses for the EA operand owner: into the field
    letter of that EA form (of its descriptor, for an extended form), or into its payload when letter is None.
    """

    owner: str
    letter: str | None = None


# Where the value of a place goes; None when the form or the EA form fixes it.
Destination = ToOperand | ToEa | None


@dataclass(frozen=True, eq=False)
class Hole:
    """A place of the line that takes values. owners names the operand that writes it and each operand it is a part
    of; registers gives, for a register name, the names of the registers it selects (a pair selects two), and codes
    its field value. into is where the value goes. A literal place takes one integer literal, not an expression.

    The place of an expression has a second axis, the distance from the instruction address to the value. An operand
    that takes a target address encodes that distance, which the instruction address decides; any other operand takes
    every distance. A symbol's distance is not known, so the distance axis holds only known values.
    """

    values: Values
    owners: tuple[str, ...] = ()
    registers: Mapping[str, frozenset[str]] = field(default_factory=dict)
    distance: Integers | None = None
    into: Destination = None
    codes: Mapping[str, int] = field(default_factory=dict)
    literal: bool = False

    def axes(self) -> tuple[Values, ...]:
        """The values of the place, then for an expression its distances."""
        if not isinstance(self.values, Integers):
            return (self.values,)
        return (self.values, self.distance if self.distance is not None else Integers.known())

    def taking(self, values: Values) -> Hole:
        return replace(self, values=values)


Part = Token | Hole


def axes(parts: Sequence[Part]) -> tuple[Values, ...]:
    """The axes of each place of the parts, in order."""
    return tuple(value for part in parts if isinstance(part, Hole) for value in part.axes())


def shape(parts: Sequence[Part]) -> tuple[str, ...]:
    """The tokens, and the kind of each place."""
    return tuple(part.text if isinstance(part, Token) else f"<{type(part.values).__name__}>" for part in parts)


@dataclass(frozen=True)
class Box:
    """The lines with one of the spellings, the shape, and in each place a value of that place."""

    spellings: frozenset[str]
    shape: tuple[str, ...]
    values: tuple[Values, ...]

    @classmethod
    def of(cls, spellings: frozenset[str], parts: Sequence[Part]) -> Box:
        return cls(spellings, shape(parts), axes(parts))

    def line(self, spelling: str, values: Sequence[Values] | None = None) -> str:
        """The source text of one line of the box, or of the box narrowed to values."""
        samples = iter(values if values is not None else self.values)
        text, notes = "", []
        for item in self.shape:
            value = next(samples) if item.startswith("<") else None
            written = value.sample() if value is not None else item
            if item == EXPRESSION:
                distance = next(samples)
                if distance != Integers.known():
                    notes.append(_at(written, distance))
            if item in SPACED:
                text += f" {written} "
            elif item == SEPARATOR:
                text += f"{written} "
            else:
                text += written
        line = f"{spelling} {text}" if text else spelling
        return line + (f" ; {'; '.join(notes)}" if notes else "")


def _at(written: str, distance: Values) -> str:
    """Where the instruction is for a target address written as written, distance away from it."""
    if written.lstrip("-").isdigit() and distance.sample().lstrip("-").isdigit():
        return f"the instruction is at {int(written) - int(distance.sample())}"
    return f"{written} is {distance.sample()} from the instruction"


def meet(first: Sequence[Values], second: Sequence[Values]) -> tuple[Values, ...] | None:
    """The values that both take in every place, or None when some place has none."""
    found = tuple(left & right for left, right in zip(first, second, strict=True))
    return found if all(found) else None


def uncovered(piece: tuple[Values, ...], covers: Sequence[Sequence[Values]]) -> tuple[Values, ...] | None:
    """A part of piece that no cover takes, or None when the covers take all of it.

    The first cover that meets the piece splits it at a place where the piece takes a value the cover does not: the
    part inside the cover at that place and the part outside. Each part is checked again. A cover before it meets no
    part of the piece.
    """
    for index, cover in enumerate(covers):
        if meet(piece, cover) is None:
            continue
        for place, (values, taken) in enumerate(zip(piece, cover, strict=True)):
            outside = values - taken
            if outside:
                inside = values & taken
                left = uncovered((*piece[:place], inside, *piece[place + 1 :]), covers[index:])
                if left is not None:
                    return left
                return uncovered((*piece[:place], outside, *piece[place + 1 :]), covers[index + 1 :])
        return None
    return piece
