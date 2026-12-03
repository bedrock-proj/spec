"""A bit pattern as the key of a collection member: encodings of one space must not match the same bits."""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass, field

from bedrock.bits import BitPattern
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

    def __str__(self) -> str:
        return self.pattern.text
