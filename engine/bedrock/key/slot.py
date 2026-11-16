from __future__ import annotations

from dataclasses import dataclass

from bedrock.key import Key


@dataclass(frozen=True)
class Slot(Key):
    """An ordered place; the position in the list is the key."""

    position: int

    def conflicts(self, other: Slot) -> bool:
        return self.position == other.position

    def __str__(self) -> str:
        return f"#{self.position}"
