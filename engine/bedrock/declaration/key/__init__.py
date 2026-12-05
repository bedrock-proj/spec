"""Collection element key abstraction and overlap-checking key spaces."""

from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Any, Self

from bedrock.declaration.error import LoadError
from bedrock.declaration.path import Path


class Key[S](ABC):
    """Abstract key over space type S whose collisions are detected by overlaps()."""

    @abstractmethod
    def overlaps(self, other: Self) -> bool:
        """Return True if this key collides with other in the same key space."""

    @abstractmethod
    def describe(self) -> str:
        """Human-readable representation for diagnostics."""


class KeySpace[K: Key[Any]]:
    """Tracks keys allocated within one collection or architectural number space."""

    def __init__(self, name: str) -> None:
        self.name = name
        self._entries: list[tuple[K, Path]] = []

    def add(self, key: K, owner: Path) -> None:
        """Register key for owner, raising LoadError if it overlaps an existing entry."""
        for existing, existing_owner in self._entries:
            if type(existing) is not type(key):
                raise LoadError(
                    f"incompatible key type {type(key).__name__} in {self.name} (expected {type(existing).__name__})",
                    path=str(owner),
                )
            if existing.overlaps(key):
                raise LoadError(
                    f"{self.name} key {key.describe()} overlaps {existing.describe()} ({existing_owner})",
                    path=str(owner),
                )
        self._entries.append((key, owner))


from bedrock.declaration.key.bit_range import BitRange  # noqa: E402
from bedrock.declaration.key.name import Name  # noqa: E402
from bedrock.declaration.key.number import Number  # noqa: E402
from bedrock.declaration.key.pattern import Pattern  # noqa: E402
from bedrock.declaration.key.slot import Slot  # noqa: E402

__all__ = ["BitRange", "Key", "KeySpace", "Name", "Number", "Pattern", "Slot"]
