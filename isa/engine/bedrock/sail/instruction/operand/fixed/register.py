"""A fixed register operand: the location of the register that the form names."""

from __future__ import annotations

from bedrock.instruction.operand.fixed.register import FixedRegisterOperand
from bedrock.sail.instruction.operand import OperandKind, Parameter
from bedrock.sail.instruction.operand.register import RegisterParameter
from bedrock.specification import Isa


class FixedRegisterOperandKind(OperandKind[FixedRegisterOperand]):
    operand_type = FixedRegisterOperand

    def parameter(self, isa: Isa, operand: FixedRegisterOperand, name: str, bits: int | None) -> Parameter:
        return RegisterParameter(name)
