from __future__ import annotations

from typing import Any

from bedrock.loader.context import LoadContext
from bedrock.loader.kind import DeclarationKind
from bedrock.operand_table import OperandTable
from bedrock.operand_table.condition_code import ConditionCodeTable
from bedrock.operand_table.memory_order import MemoryOrderTable
from bedrock.unit import Unit


class OperandTableKind[T: OperandTable[Any]](DeclarationKind[Unit, T]):
    def check(self, context: LoadContext, unit: Unit, table: T) -> None:
        table.check()


CONDITION_CODE = OperandTableKind[ConditionCodeTable]("condition_code", "condition_code.yaml", ConditionCodeTable)
MEMORY_ORDER = OperandTableKind[MemoryOrderTable]("memory_order", "memory_order.yaml", MemoryOrderTable)
