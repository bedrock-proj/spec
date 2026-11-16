"""Sizes: named operand widths in bytes."""

from __future__ import annotations

from pydantic import Field

from bedrock.entity import Entity


class Size(Entity):
    named_by_key = True

    bytes: int = Field(gt=0)
