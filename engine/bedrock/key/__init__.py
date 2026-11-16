from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Self


class Key(ABC):
    """A key declared by a member. The key kind decides whether two keys in one space conflict."""

    @abstractmethod
    def conflicts(self, other: Self) -> bool: ...
