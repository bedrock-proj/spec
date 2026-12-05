"""A register pair operand: the location of the pair that its field selects."""

from __future__ import annotations

from dataclasses import dataclass

from bedrock.instruction.operand.register.pair import RegisterPairOperand
from bedrock.sail.instruction.operand import OperandKind, Parameter
from bedrock.specification import Isa


@dataclass(frozen=True)
class PairParameter:
    name: str


class RegisterPairOperandKind(OperandKind[RegisterPairOperand]):
    operand_type = RegisterPairOperand

    def parameter(self, isa: Isa, operand: RegisterPairOperand, name: str, bits: int | None) -> Parameter:
        return PairParameter(name)
