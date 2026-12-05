"""An EA operand: the operand that its effective address descriptor selects."""

from __future__ import annotations

from dataclasses import dataclass

from bedrock.instruction.operand.ea import EaOperand
from bedrock.sail.instruction.operand import OperandKind, Parameter
from bedrock.specification import Isa


@dataclass(frozen=True)
class EaParameter:
    name: str


class EaOperandKind(OperandKind[EaOperand]):
    operand_type = EaOperand

    def parameter(self, isa: Isa, operand: EaOperand, name: str, bits: int | None) -> Parameter:
        return EaParameter(name)
