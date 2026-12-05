"""The DWARF column of the saved PC of an interrupted context (U-163)."""

from __future__ import annotations

from typing import Literal

from bedrock.elf.dwarf.number import DwarfNumber
from bedrock.specification import Isa


class EventReturnColumn(DwarfNumber):
    """The column that holds the saved PC of an interrupted context in the unwind description of an event handler.
    It names no register.
    """

    column: Literal["event_return_address"]

    def count(self, isa: Isa) -> int:
        return 1

    def owner(self, number: int, isa: Isa) -> str:
        return "the event return-address column"
