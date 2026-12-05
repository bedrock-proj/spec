"""A table operand: the row of its value table that its field encodes."""

from __future__ import annotations

from dataclasses import dataclass

from bedrock.instruction.operand.table import TableOperand
from bedrock.sail.instruction.operand import OperandKind, Parameter
from bedrock.sail.value_table import type_name
from bedrock.specification import Isa


@dataclass(frozen=True)
class EnumParameter:
    """A parameter of the enum `enum`."""

    name: str
    enum: str


class TableOperandKind(OperandKind[TableOperand]):
    operand_type = TableOperand

    def parameter(self, isa: Isa, operand: TableOperand, name: str, bits: int | None) -> Parameter:
        return EnumParameter(name, type_name(isa, operand.table.target))
