from __future__ import annotations

from typing import Literal

from pydantic import ConfigDict

from bedrock.instruction.operand.mixin.table_values import TableValuesMixin
from bedrock.register.group_selector import GroupSelectorMixin
from bedrock.size import Size
from bedrock.size.set import SizeSet


class EaRegisterField(GroupSelectorMixin):
    """A register field of an EA encoding."""

    model_config = ConfigDict(extra="forbid")


class EaSizeField(TableValuesMixin[SizeSet]):
    """The payload size field of a compact encoding (U-269): the row of the size set that the field value selects is
    the size of the payload. allowed or excluded narrows the values that the form takes.
    """

    model_config = ConfigDict(extra="forbid")

    kind: Literal["size"]

    def check_field_width(self, letter: str, width: int, where: str) -> None:
        """The size set fits the field. Needs resolved references."""
        self.field_values(letter, width, where)

    def sizes(self, letter: str, width: int, where: str) -> list[tuple[int, Size]]:
        """Each value that field letter of width bits takes and the size it selects, in table order."""
        values = self.field_values(letter, width, where)
        return [(row.value, row.target) for row in self.table.get().rows if values is None or row.value in values]


EaField = EaRegisterField | EaSizeField
