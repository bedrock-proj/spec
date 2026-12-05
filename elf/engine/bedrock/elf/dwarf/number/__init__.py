"""An entry of the DWARF register number table (U-163): a number, or the first of consecutive numbers, that the table
assigns. Each kind of entry is in its own module below this one.
"""

from __future__ import annotations

from pydantic import BaseModel, ConfigDict, Field

from bedrock.register import Register
from bedrock.specification import Isa


class DwarfNumber(BaseModel):
    """A number, or the first of consecutive numbers, that the table assigns."""

    model_config = ConfigDict(extra="forbid")

    number: int = Field(ge=0)

    def registers(self, isa: Isa) -> tuple[Register, ...]:
        """The registers that have the numbers, in number order. Needs resolved references."""
        return ()

    def count(self, isa: Isa) -> int:
        """How many consecutive numbers the entry assigns. Needs resolved references."""
        raise NotImplementedError

    def owner(self, number: int, isa: Isa) -> str:
        """What has one of the numbers, for a message."""
        raise NotImplementedError
