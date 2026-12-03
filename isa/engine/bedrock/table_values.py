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
        return self.constrained_values(self.table.get().values, width, f"{where}: {self.name}")

    def payload_values(self, bits: int, where: str) -> frozenset[int] | None:
        """A payload holds more bits than the table: a value outside the rows it allows is reserved."""
        return self.constrained_values(self.table.get().values, bits, f"{where}: {self.name}")

    def check_field(self, letter: str, width: int, where: str) -> None:
        self._check_width(width, f"{where}: field {letter}")

    def check_bits(self, bits: int, where: str) -> None:
        self._check_width(bits, f"{where}: {self.name}")

    def _check_width(self, bits: int, what: str) -> None:
        """Fails unless bits bits hold every value of the table; what names the bits."""
        source = self.table.get()
        if source.width > bits:
            raise LoadError(f"{what} is {bits} bits; {source.path} needs {source.width}")

    def allowed_names(self, where: str) -> list[str]:
        """The table's names, other spellings included, whose values this operand allows, in table order."""
        source = self.table.get()
        values = self.constrained_values(source.values, source.width, f"{where}: {self.name}")
        return [name for name, value in source.values.items() if values is None or value in values]
