"""DWARF numbers of registers (U-163). The kinds of register entry are in their own modules below this one."""

from __future__ import annotations

from bedrock.declaration.reference import Ref
from bedrock.elf.dwarf.number import DwarfNumber
from bedrock.specification import Isa
from bedrock.unit import Unit


class RegisterNumbers(DwarfNumber):
    """Numbers of registers. requires is the extension that must be present for the numbers to be assigned; without
    it, the numbers are assigned in every program.
    """

    requires: Ref[Unit] | None = None

    def count(self, isa: Isa) -> int:
        return len(self.registers(isa))

    def owner(self, number: int, isa: Isa) -> str:
        return str(self.registers(isa)[number - self.number].path)
