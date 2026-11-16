from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from bedrock.key import Key
from bedrock.key.scope import CollectionScope


@dataclass(frozen=True)
class BitRange[W: int](Key[CollectionScope]):
    """Bits msb..lsb of a W-bit pattern. A field's range is the run of its letter in the owner's bit patterns."""

    msb: int
    lsb: int
    noun = "bits"

    def conflicts(self, other: BitRange[Any]) -> bool:
        return self.lsb <= other.msb and other.lsb <= self.msb

    @classmethod
    def of(cls, member: Any, label: str | None, position: int, owner: Any, width: int | None) -> list[Key[Any]]:
        patterns = owner.bit_patterns()
        if label is None or not patterns:
            return []
        run = patterns[0].run(label)
        return [cls(run.msb, run.lsb)]

    def __str__(self) -> str:
        return f"[{self.msb}:{self.lsb}]"
