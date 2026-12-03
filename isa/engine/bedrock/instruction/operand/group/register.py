from __future__ import annotations

from enum import StrEnum
from typing import ClassVar, Literal

from bedrock.instruction.operand.group import GroupOperand
from bedrock.instruction.operand.place import Place


class OperandRegisterRole(StrEnum):
    """value reads or writes the register; address uses its value as a memory address ([Rn(r)])."""

    VALUE = "value"
    ADDRESS = "address"


class RegisterOperand(GroupOperand):
    """Encodes a register of the group by its encoding number."""

    places: ClassVar = frozenset({Place.FIELD})

    syntax_field: ClassVar[str] = "notation"

    kind: Literal["register"]
    role: OperandRegisterRole = OperandRegisterRole.VALUE

    def group_syntax(self) -> str | None:
        return self.group.get().notation

    def summary(self) -> str:
        if self.role is OperandRegisterRole.ADDRESS:
            return f"{self.notation(None)} holding an address"
        return f"{self.notation(None)} register"
