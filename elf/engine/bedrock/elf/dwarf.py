"""DWARF register numbers (U-163): registers by path, a range numbered from its first number. A number no entry
assigns is reserved.
"""

from __future__ import annotations

from pydantic import BaseModel, ConfigDict, Field

from bedrock.entity import Entity
from bedrock.errors import LoadError
from bedrock.loader.context import LoadContext
from bedrock.loader.kind import DeclarationKind
from bedrock.loader.registry import Registry
from bedrock.ref import Ref
from bedrock.register import Register
from bedrock.register.range import RegisterRange
from bedrock.unit import Unit


class DwarfNumber(BaseModel):
    """The DWARF number of one register, or the first number of a range. requires is the extension that must be present
    for the number to be assigned; without it, the number is assigned in every program.
    """

    model_config = ConfigDict(extra="forbid")

    number: int = Field(ge=0)
    requires: Ref[Unit] | None = None

    def registers(self, registry: Registry) -> list[Register]:
        """The registers in number order. Needs resolved references."""
        raise NotImplementedError


class RegisterNumber(DwarfNumber):
    target: Ref[Register] = Field(alias="register")

    def registers(self, registry: Registry) -> list[Register]:
        return [self.target.get()]


class RangeNumbers(DwarfNumber):
    span: RegisterRange = Field(alias="registers")

    def registers(self, registry: Registry) -> list[Register]:
        return self.span.expand(registry)


class DwarfNumbers(Entity):
    """The DWARF number of each register that has one. return_address is the CIE return-address register."""

    description: str
    return_address: Ref[Register]
    numbers: list[RegisterNumber | RangeNumbers]

    def assigned(self, registry: Registry) -> list[tuple[int, Register]]:
        """Each number and its register, in declaration order. Needs resolved references."""
        return [
            (entry.number + offset, register)
            for entry in self.numbers
            for offset, register in enumerate(entry.registers(registry))
        ]


class DwarfKind(DeclarationKind[object, DwarfNumbers]):
    def check(self, context: LoadContext, owner: object, numbers: DwarfNumbers) -> None:
        seen: dict[int, Register] = {}
        registers: set[str] = set()
        for number, register in numbers.assigned(context.registry):
            if number in seen:
                raise LoadError(f"{numbers.path}: {number} is the number of {seen[number].path} and {register.path}")
            if register.path in registers:
                raise LoadError(f"{numbers.path}: {register.path} has two numbers")
            seen[number] = register
            registers.add(register.path)
        if numbers.return_address.path not in registers:
            raise LoadError(f"{numbers.path}: the return-address register {numbers.return_address.path} has no number")


DWARF = DwarfKind("dwarf", "dwarf.yaml", DwarfNumbers)
