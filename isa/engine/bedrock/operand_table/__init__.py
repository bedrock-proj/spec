"""Value tables that instruction operands select from. Each table type says where its operand appears in syntax."""

from __future__ import annotations

from typing import Any, ClassVar

from bedrock.errors import LoadError
from bedrock.instruction.syntax import SyntaxPlace
from bedrock.loader.context import LoadContext
from bedrock.value_table import ValueTable
from bedrock.value_table.named import TableValue


class OperandTable[V: TableValue](ValueTable[V]):
    syntax_place: ClassVar[SyntaxPlace]

    @classmethod
    def select(
        cls, data: Any, parent: Any, context: LoadContext, origin: str, relative: str
    ) -> type[OperandTable[Any]]:
        """A table an instruction names: its kind picks a table type the unit's engine code contributes."""
        if cls is not OperandTable:
            return cls
        kinds = context.visible_members(OperandTable, origin)
        kind = data.get("kind") if isinstance(data, dict) else None
        if kind not in kinds:
            raise LoadError(f"{relative}: an instruction's table has kind {', '.join(sorted(kinds))}, not {kind!r}")
        chosen: type[OperandTable[Any]] = kinds[kind]
        return chosen
