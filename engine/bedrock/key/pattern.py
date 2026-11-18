from __future__ import annotations

from collections.abc import Mapping, Sequence
from dataclasses import dataclass, field
from typing import Any

from bedrock.bits import BitPattern, FieldRun
from bedrock.key import Key
from bedrock.key.scope import KeyScope


@dataclass(frozen=True)
class Pattern[S: KeyScope](Key[S]):
    """A bit pattern. allowed maps a letter to its allowed values; a letter without an entry takes every value."""

    pattern: BitPattern
    allowed: Mapping[str, frozenset[int]] = field(default_factory=dict)
    noun = "patterns"

    def conflicts(self, other: Pattern[S]) -> bool:
        a, b = self.pattern, other.pattern
        if a.width != b.width:
            return False
        common = a.fixed_mask & b.fixed_mask
        if (a.fixed_value ^ b.fixed_value) & common:
            return False
        return not (self._excludes(other) or other._excludes(self))

    def _excludes(self, other: Pattern[S]) -> bool:
        """Some allowed set of this pattern misses the other's fixed bits.

        Or misses the allowed set of the other's field at the same bits.
        """
        for run in self.pattern.runs:
            allowed = self.allowed.get(run.letter)
            if allowed is None:
                continue
            if not allowed & other.pattern.values_in(run.msb, run.lsb):
                return True
            twin = other.pattern.run_at(run.msb, run.lsb)
            if twin is not None and (twin_allowed := other.allowed.get(twin.letter)) is not None:
                if not allowed & twin_allowed:
                    return True
        return False

    def limit(self, run: FieldRun) -> frozenset[int] | None:
        """The values the run's field takes when its allowed set leaves out a value of its width, else None."""
        allowed = self.allowed.get(run.letter)
        return allowed if allowed is not None and len(allowed) < 1 << run.width else None

    def __str__(self) -> str:
        return self.pattern.text


def uncovered[S: KeyScope](patterns: Sequence[Pattern[S]], domain: Pattern[S]) -> list[str]:
    """The bit strings of domain that no pattern matches, as strings of 0, 1 and x (any value).

    A pattern matches a bit string when its fixed bits agree and each field with an allowed set takes an allowed
    value there. A part of domain, all of whose bits start free, splits into its 0 and 1 halves at one bit at a time
    until a pattern matches every string of the part or none matches any string of it. The bit is the most
    significant free bit that a pattern still matching the part fixes or limits, or that domain does while the part
    is not inside it. A part where patterns match only through
    values their allowed sets exclude is therefore uncovered. Strings outside domain's allowed values are left out.
    A reserved bit (_) of a pattern takes every value, like a field bit without an allowed set.
    """
    return _uncovered(list(patterns), domain, FREE * domain.pattern.width)


# A free bit of a part in _uncovered; BitPattern reads it as a reserved bit, which no run takes.
FREE = "_"


def _uncovered[S: KeyScope](patterns: list[Pattern[S]], domain: Pattern[S], part: str) -> list[str]:
    cube: Pattern[S] = Pattern(BitPattern.parse(part))
    if not domain.conflicts(cube):
        return []
    matching = [pattern for pattern in patterns if pattern.conflicts(cube)]
    inside = _covers(domain, cube.pattern)
    if not matching and inside:
        return [part.replace(FREE, "x")]
    if any(_covers(pattern, cube.pattern) for pattern in matching):
        return []
    deciding = matching if inside else [domain, *matching]
    index = next(
        index
        for index, bit in enumerate(part)
        if bit == FREE and any(_limits(pattern, len(part) - 1 - index) for pattern in deciding)
    )
    return [found for bit in "01" for found in _uncovered(matching, domain, part[:index] + bit + part[index + 1 :])]


def _covers(pattern: Pattern[Any], part: BitPattern) -> bool:
    """pattern matches every bit string of part, whose bits are fixed or free."""
    if pattern.pattern.fixed_mask & ~part.fixed_mask:
        return False
    if (pattern.pattern.fixed_value ^ part.fixed_value) & pattern.pattern.fixed_mask:
        return False
    return all(
        part.values_in(run.msb, run.lsb) <= allowed
        for run in pattern.pattern.runs
        if (allowed := pattern.allowed.get(run.letter)) is not None
    )


def _limits(pattern: Pattern[Any], position: int) -> bool:
    """pattern fixes the bit at position (0 is the rightmost) or holds it in a field with a limit."""
    if pattern.pattern.fixed_mask >> position & 1:
        return True
    return any(run.lsb <= position <= run.msb and pattern.limit(run) is not None for run in pattern.pattern.runs)
