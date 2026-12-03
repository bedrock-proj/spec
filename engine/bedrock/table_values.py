from __future__ import annotations

from typing import Any

from bedrock.errors import LoadError
from bedrock.ref import Ref
from bedrock.value_constraint import ValueConstraintMixin
from bedrock.value_table import ValueTable


class TableValuesMixin[T: ValueTable[Any]](ValueConstraintMixin):
    """The operand selects a row of its table; the field holds every row value."""

    table: Ref[T]

    def field_values(self, letter: str, width: int, where: str) -> frozenset[int] | None:
        source = self.table.get()
        if source.width > width:
            raise LoadError(f"{where}: field {letter} is {width} bits; {source.path} needs {source.width}")
        return self.constrained_values(source.values, width, f"{where}: {self.name}")

    def payload_values(self, bits: int, where: str) -> frozenset[int] | None:
        """A payload holds more bits than the table: a value outside the rows it allows is reserved."""
        self.check_bits(bits, where)
        return self.constrained_values(self.table.get().values, bits, f"{where}: {self.name}")

    def check_bits(self, bits: int, where: str) -> None:
        source = self.table.get()
        if source.width > bits:
            raise LoadError(f"{where}: {self.name} is {bits} bits; {source.path} needs {source.width}")

    def allowed_names(self, where: str) -> list[str]:
        """The table's names, other spellings included, whose values this operand allows, in table order."""
        source = self.table.get()
        values = self.constrained_values(source.values, source.width, f"{where}: {self.name}")
        return [name for name, value in source.values.items() if values is None or value in values]
