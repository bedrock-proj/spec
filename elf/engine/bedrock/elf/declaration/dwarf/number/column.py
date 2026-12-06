"""A DWARF number for a column that is not a register."""

from typing import Literal

from bedrock.declaration.main import Declaration


class DwarfColumnNumberDeclaration(Declaration):
    """A number for a column of the call frame table that is not a register."""

    number: int
    column: Literal["event_return_address"]
