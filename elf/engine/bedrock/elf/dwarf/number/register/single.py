"""The DWARF number of one register (U-163)."""

from __future__ import annotations

from pydantic import Field

from bedrock.declaration.reference import Ref
from bedrock.elf.dwarf.number.register import RegisterNumbers
from bedrock.register import Register
from bedrock.specification import Isa


class RegisterNumber(RegisterNumbers):
    """The number of one register."""

    target: Ref[Register] = Field(alias="register")

    def registers(self, isa: Isa) -> tuple[Register, ...]:
        return (self.target.target,)
