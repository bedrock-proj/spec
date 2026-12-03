"""Sizes: named operand widths in bytes."""

from __future__ import annotations

from pydantic import Field

from bedrock.entity import Entity


class Size(Entity):
    """title is the name of the size in words, such as Byte."""

    named_by_key = True

    bytes: int = Field(gt=0)
    title: str = Field(min_length=1)

    @property
    def bits(self) -> int:
        return self.bytes * 8
