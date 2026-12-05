"""`FloatConditionTable` declaring IEEE 754 comparison relation bits (`FLOAT_CONDITION`, D5)."""

from __future__ import annotations

from typing import ClassVar

from bedrock.declaration.error import LoadError
from bedrock.declaration.kind import Kind
from bedrock.declaration.specification import Spec
from bedrock.layout import LayoutMixin
from bedrock.layout.field import Field as LayoutField
from bedrock.value_table import Row, ValueTable


class Relation(LayoutField):
    """Bit position of one IEEE 754 comparison relation inside a condition value."""

    ordering: bool = False


class FloatConditionTable(ValueTable[Row], LayoutMixin[Relation]):
    """Floating-point condition mnemonic suffix table with per-bit IEEE 754 relation flags."""

    syntax_place: ClassVar[str] = "mnemonic"

    def check(self, _spec: Spec | None = None) -> None:
        """Verify every condition bit is a 1-bit relation field with no reserved gaps."""
        if self.layout is None:
            raise LoadError(f"{self.path}: FloatConditionTable requires a bit layout", file=self.source_file)
        if self.layout.pattern.fixed_mask_and_value()[0] != 0 or "_" in self.layout.pattern.bits:
            raise LoadError(f"{self.path}: every bit of a floating-point condition value must be a relation")
        if self.width > self.layout.width:
            raise LoadError(f"{self.path}: values exceed {self.layout.width}-bit condition layout")
        for letter, relation in self.layout.labelled():
            if self.layout.bits_of(letter).width != 1:
                raise LoadError(f"{relation.path}: condition relation must occupy exactly 1 bit")

    def relations(self, row: Row) -> tuple[Relation, ...]:
        """Return `Relation` fields active for `row`, ordered from bit 0 upwards."""
        assert self.layout is not None
        ranked = sorted(
            ((self.layout.bits_of(letter).lsb, rel) for letter, rel in self.layout.labelled()),
            key=lambda item: item[0],
        )
        return tuple(rel for bit, rel in ranked if (row.value >> bit) & 1)

    def signals_on_quiet_nan(self, row: Row) -> bool:
        """True when `row` holds a single ordering relation (IEEE 754 signaling compare)."""
        return sum(rel.ordering for rel in self.relations(row)) == 1


def register_float_condition_members(table: FloatConditionTable, spec: Spec) -> None:
    """Register both row encodings and relation layout fields on `spec`."""
    table.register_rows(spec)
    table.register_fields(spec)


FLOAT_CONDITION: Kind[FloatConditionTable] = Kind(model=FloatConditionTable, file="float_condition.yaml")
