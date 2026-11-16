from __future__ import annotations

from typing import Any

from bedrock.errors import LoadError
from bedrock.instruction.operand.mixin.value_constraint import ValueConstraintMixin
from bedrock.ref import Ref
from bedrock.value_table import ValueTable


class TableValuesMixin[T: ValueTable[Any]](ValueConstraintMixin):
    """The operand selects a row of its table; the field holds every row value."""

    table: Ref[T]

    def field_values(self, letter: str, width: int, where: str) -> frozenset[int] | None:
        source = self.table.get()
        if source.width > width:
            raise LoadError(f"{where}: field {letter} is {width} bits; {source.path} needs {source.width}")
        return self.constrained_values(source.values, width, f"{where}: {self.name}")

    def check_bits(self, bits: int, where: str) -> None:
        source = self.table.get()
        if source.width > bits:
            raise LoadError(f"{where}: {self.name} is {bits} bits; {source.path} needs {source.width}")
