"""A register operand: the location of the register that its field selects."""

from __future__ import annotations

from dataclasses import dataclass

from bedrock.instruction.operand.register import RegisterOperand
from bedrock.sail.instruction.operand import OperandKind, Parameter
from bedrock.specification import Isa


@dataclass(frozen=True)
class RegisterParameter:
    name: str


class RegisterOperandKind(OperandKind[RegisterOperand]):
    operand_type = RegisterOperand

    def parameter(self, isa: Isa, operand: RegisterOperand, name: str, bits: int | None) -> Parameter:
        return RegisterParameter(name)
