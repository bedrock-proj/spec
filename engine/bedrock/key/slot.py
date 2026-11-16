from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from bedrock.key import Key
from bedrock.key.scope import CollectionScope


@dataclass(frozen=True)
class Slot(Key[CollectionScope]):
    """An ordered place; the position in the collection is the key."""

    position: int
    noun = "slots"

    def conflicts(self, other: Slot) -> bool:
        return self.position == other.position

    @classmethod
    def of(cls, member: Any, label: str | None, position: int, owner: Any, width: int | None) -> list[Key[Any]]:
        return [cls(position)]

    def __str__(self) -> str:
        return f"#{self.position}"
