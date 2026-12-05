"""A size operand: the size of its size set that its field encodes."""

from __future__ import annotations

from bedrock.instruction.operand.size import SizeOperand
from bedrock.sail.instruction.operand import OperandKind, Parameter
from bedrock.sail.instruction.operand.table import EnumParameter
from bedrock.sail.size import type_name
from bedrock.specification import Isa


class SizeOperandKind(OperandKind[SizeOperand]):
    operand_type = SizeOperand

    def parameter(self, isa: Isa, operand: SizeOperand, name: str, bits: int | None) -> Parameter:
        return EnumParameter(name, type_name(operand.table.target))
