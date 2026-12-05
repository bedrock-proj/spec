"""Abstract linear-address bit field inside `PageTable` (D5)."""

from __future__ import annotations

from abc import ABC
from typing import Self

from bedrock.layout.field import Field


class AddressField(Field, ABC):
    """Abstract base for sign, index, and offset fields in `PageTable.layout`."""

    def __new__(cls, *args: object, **kwargs: object) -> Self:
        if cls is AddressField:
            raise TypeError("AddressField is abstract and must be subclassed")
        return super().__new__(cls)
