"""Floating-point conditions: a value whose layout has a bit for each IEEE 754 relation; the condition is true in the
relations whose bits are set.
"""

from __future__ import annotations

from bedrock.bits.field import BitField
from bedrock.bits.layout import LayoutMixin
from bedrock.errors import LoadError
from bedrock.notation import SyntaxPlace
from bedrock.operand_table import OperandTable
from bedrock.operand_table.kind import OperandTableKind
from bedrock.value_table.named import TableValue


class Relation(BitField):
    """An IEEE 754 relation of two values. ordering marks a relation that orders the two values."""

    ordering: bool = False


class FloatConditionTable(OperandTable[TableValue], LayoutMixin[Relation]):
    """The condition name is the mnemonic's suffix (VFCMPcc → VFCMPLT). The layout gives the bit of each relation."""

    syntax_place = SyntaxPlace.MNEMONIC

    def check(self) -> None:
        super().check()
        if self.layout is None or self.layout.reserved_mask:
            raise LoadError(f"{self.path}: every bit of a floating-point condition value is a relation")
        if self.width > self.layout.width:
            raise LoadError(f"{self.path}: a floating-point condition value has {self.layout.width} bits")
        for letter, relation in self.fields.labelled():
            if self.layout.run(letter).width != 1:
                raise LoadError(f"{relation.path}: a relation is one bit of the condition value")

    def relations(self, condition: TableValue) -> list[Relation]:
        """The relations in which condition is true, from bit 0: the relations of its set bits."""
        assert self.layout is not None
        runs = [(self.layout.run(letter).lsb, relation) for letter, relation in self.fields.labelled()]
        return [relation for bit, relation in sorted(runs, key=lambda run: run[0]) if condition.value >> bit & 1]

    def signals_on_quiet_nan(self, condition: TableValue) -> bool:
        """True when condition holds exactly one ordering relation."""
        return sum(relation.ordering for relation in self.relations(condition)) == 1


FLOAT_CONDITION = OperandTableKind[FloatConditionTable]("float_condition", "float_condition.yaml", FloatConditionTable)
