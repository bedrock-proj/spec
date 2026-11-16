from __future__ import annotations

from pydantic import Field

from bedrock.instruction.operand import Access, Operand, Width
from bedrock.instruction.operand.fixed import FixedOperandMixin
from bedrock.ref import Ref
from bedrock.register import Register


class FixedRegisterOperand(Operand, FixedOperandMixin):
    """A register the form names by path instead of encoding it (SP in ADD.Q 8, SP)."""

    target: Ref[Register] = Field(alias="register")
    access: Access
    width: Width | None = None
