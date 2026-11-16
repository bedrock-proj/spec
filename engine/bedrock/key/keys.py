from __future__ import annotations

from dataclasses import dataclass
from typing import TypeVar

from bedrock.key import Key

K1 = TypeVar("K1", bound=Key)
K2 = TypeVar("K2", bound=Key)


@dataclass(frozen=True)
class Keys[K1: Key, K2: Key]:
    """Two keys declared together; each is checked in its own space."""

    first: K1
    second: K2
