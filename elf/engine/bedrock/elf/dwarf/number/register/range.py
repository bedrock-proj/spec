"""The DWARF numbers of a range of registers (U-163)."""

from __future__ import annotations

from pydantic import Field

from bedrock.elf.dwarf.number.register import RegisterNumbers
from bedrock.register import Register
from bedrock.register.set import RegisterSet
from bedrock.specification import Isa


class RangeNumbers(RegisterNumbers):
    """The numbers of a range of registers, from number on."""

    span: RegisterSet = Field(alias="registers")

    def registers(self, isa: Isa) -> tuple[Register, ...]:
        return self.span.expand(isa)
