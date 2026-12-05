"""The DWARF numbers of the control registers (U-163)."""

from __future__ import annotations

from typing import Literal

from bedrock.control_register import SELECTOR_BITS
from bedrock.elf.dwarf.number import DwarfNumber
from bedrock.specification import Isa


class ControlRegisterNumbers(DwarfNumber):
    """The control registers: the number of each is number plus its selector. A number whose selector selects no
    control register is reserved.
    """

    control_registers: Literal["selector"]

    def count(self, isa: Isa) -> int:
        return 1 << SELECTOR_BITS

    def owner(self, number: int, isa: Isa) -> str:
        return "the control registers"
