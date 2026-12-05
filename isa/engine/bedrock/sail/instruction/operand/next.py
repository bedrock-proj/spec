"""The instruction that follows a repeat prefix, which gives the prefix no value."""

from __future__ import annotations

from dataclasses import dataclass

from bedrock.instruction.operand.next import NextInstructionOperand
from bedrock.sail.instruction.operand import OperandKind, Parameter
from bedrock.specification import Isa


@dataclass(frozen=True)
class NoValueParameter:
    name: str


class NextInstructionOperandKind(OperandKind[NextInstructionOperand]):
    operand_type = NextInstructionOperand

    def parameter(self, isa: Isa, operand: NextInstructionOperand, name: str, bits: int | None) -> Parameter:
        return NoValueParameter(name)
