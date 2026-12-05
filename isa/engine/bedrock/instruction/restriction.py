"""Form-level operand overlap and bit-field sum restrictions (U-078, U-116, U-195)."""

from __future__ import annotations

from enum import StrEnum

from pydantic import BaseModel, ConfigDict, Field


class OverlapRule(StrEnum):
    """Hardware reaction when two operands select the same register or alias."""

    ILLEGAL_INSTRUCTION = "illegal_instruction"


class OverlapRestriction(BaseModel):
    """Forbids two or more operands in a form from naming the same register."""

    model_config = ConfigDict(frozen=True, extra="forbid")

    operands: tuple[str, ...] = Field(min_length=2)
    rule: OverlapRule


class SumRestriction(BaseModel):
    """Requires `(op_1 + 1 + op_2)` (e.g., bit-field `lsb + width`) not to exceed `below`."""

    model_config = ConfigDict(frozen=True, extra="forbid")

    operands: tuple[str, ...] = Field(min_length=2)
    below: str = Field(min_length=1)
