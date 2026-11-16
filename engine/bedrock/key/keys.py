from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from bedrock.key import Key
from bedrock.key.scope import CollectionScope


@dataclass(frozen=True)
class Keys[K1: Key[Any], K2: Key[Any]](Key[CollectionScope]):
    """Two keys declared together. Each is checked in its own scope; a collection reads them as two key specs."""

    first: K1
    second: K2
    noun = "keys"

    def conflicts(self, other: Keys[K1, K2]) -> bool:
        return self.first.conflicts(other.first) or self.second.conflicts(other.second)
