"""Floating-point conditions: a 4-bit value whose bits are the IEEE 754 relations in which the condition is true."""

from __future__ import annotations

from enum import IntEnum

from bedrock.errors import LoadError
from bedrock.instruction.syntax import SyntaxPlace
from bedrock.operand_table import OperandTable
from bedrock.operand_table.kind import OperandTableKind
from bedrock.value_table.named import TableValue


class Relation(IntEnum):
    """An IEEE 754 relation of two values, by the bit of a condition value that stands for it."""

    GREATER = 0
    EQUAL = 1
    LESS = 2
    UNORDERED = 3


class FloatCondition(TableValue):
    def relations(self) -> list[Relation]:
        """The relations in which the condition is true: the set bits of its value."""
        return [relation for relation in Relation if self.value >> relation & 1]

    @property
    def signals_on_quiet_nan(self) -> bool:
        """True for an ordering predicate: it holds exactly one of less and greater."""
        relations = self.relations()
        return (Relation.LESS in relations) != (Relation.GREATER in relations)


class FloatConditionTable(OperandTable[FloatCondition]):
    """The condition name is the mnemonic's suffix (VFCMPcc → VFCMPLT)."""

    syntax_place = SyntaxPlace.MNEMONIC

    def check(self) -> None:
        super().check()
        if self.width > len(Relation):
            raise LoadError(f"{self.path}: a floating-point condition value has {len(Relation)} bits")


FLOAT_CONDITION = OperandTableKind[FloatConditionTable]("float_condition", "float_condition.yaml", FloatConditionTable)
