"""The lines an encoding takes: a mnemonic spelling, then tokens and places in a fixed shape, each place with the
values it takes. A union of such boxes is every line of an encoding.
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from dataclasses import dataclass, field, replace

from bedrock.statement.value import Values

# The tokens that a line writes with a space on each side, and the token that a space follows.
SPACED = frozenset({"+", "*"})
SEPARATOR = ","


@dataclass(frozen=True)
class Token:
    """Characters that the line writes as they are: [ ] + * : ++ -- ( ) , or a fixed name."""

    text: str


@dataclass(frozen=True, eq=False)
class Hole:
    """A place of the line that takes values. owners names the operand that writes it and each operand it is a part
    of; registers gives, for a register name, the registers that the name selects (a pair selects two).
    """

    values: Values
    owners: tuple[str, ...] = ()
    registers: Mapping[str, frozenset[str]] = field(default_factory=dict)

    def taking(self, values: Values) -> Hole:
        return replace(self, values=values)


Part = Token | Hole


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
        return cls(spellings, shape(parts), tuple(part.values for part in parts if isinstance(part, Hole)))

    def line(self, spelling: str, values: Sequence[Values] | None = None) -> str:
        """The source text of one line of the box, or of the box narrowed to values."""
        samples = iter(values if values is not None else self.values)
        text = ""
        for item in self.shape:
            written = next(samples).sample() if item.startswith("<") else item
            if item in SPACED:
                text += f" {written} "
            elif item == SEPARATOR:
                text += f"{written} "
            else:
                text += written
        return f"{spelling} {text}" if text else spelling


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
