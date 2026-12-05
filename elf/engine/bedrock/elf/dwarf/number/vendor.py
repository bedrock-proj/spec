"""The DWARF numbers that vendor extensions give meanings (U-163)."""

from __future__ import annotations

from pydantic import Field

from bedrock.elf.dwarf.number import DwarfNumber
from bedrock.specification import Isa


class VendorNumbers(DwarfNumber):
    """vendor_numbers numbers from number on that vendor extensions give meanings."""

    vendor_numbers: int = Field(gt=0)

    def count(self, isa: Isa) -> int:
        return self.vendor_numbers

    def owner(self, number: int, isa: Isa) -> str:
        return "the vendor numbers"
