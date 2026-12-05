"""Abstract autoupdate rule for effective-address index/base updates (D5)."""

from __future__ import annotations

from abc import ABC
from typing import ClassVar, Self


class UpdateRule(ABC):
    """Named autoupdate amount applied by postincrement/predecrement EA forms."""

    name: ClassVar[str]

    def __new__(cls, *args: object, **kwargs: object) -> Self:
        if cls is UpdateRule:
            raise TypeError("UpdateRule is abstract and must be subclassed")
        return super().__new__(cls)
