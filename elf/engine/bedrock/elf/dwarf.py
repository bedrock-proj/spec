"""DWARF register numbers (U-163): registers by path, a range numbered from its first number, and the numbers that
name no register. A number no entry assigns is reserved.
"""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

from bedrock.control_register import ControlRegister
from bedrock.entity import Entity
from bedrock.errors import LoadError
from bedrock.loader.context import LoadContext
from bedrock.loader.kind import DeclarationKind
from bedrock.loader.registry import Registry
from bedrock.ref import Ref
from bedrock.register import Register
from bedrock.register.range import RegisterRange
from bedrock.unit import ExtensionUnit


class DwarfNumber(BaseModel):
    """A number, or the first of consecutive numbers, that the table assigns."""

    model_config = ConfigDict(extra="forbid")

    number: int = Field(ge=0)

    def count(self, registry: Registry) -> int:
        """How many consecutive numbers the entry assigns. Needs resolved references."""
        raise NotImplementedError

    def registers(self, registry: Registry) -> list[Register]:
        """The registers that have the numbers, in number order. Needs resolved references."""
        return []

    def owner(self, number: int, registry: Registry) -> str:
        """What has one of the numbers, for a message."""
        raise NotImplementedError


class RegisterNumbers(DwarfNumber):
    """Numbers of registers. requires is the extension that must be present for the numbers to be assigned; without
    it, the numbers are assigned in every program.
    """

    requires: Ref[ExtensionUnit] | None = None

    def count(self, registry: Registry) -> int:
        return len(self.registers(registry))

    def owner(self, number: int, registry: Registry) -> str:
        return self.registers(registry)[number - self.number].path


class RegisterNumber(RegisterNumbers):
    target: Ref[Register] = Field(alias="register")

    def registers(self, registry: Registry) -> list[Register]:
        return [self.target.get()]


class RangeNumbers(RegisterNumbers):
    span: RegisterRange = Field(alias="registers")

    def registers(self, registry: Registry) -> list[Register]:
        return self.span.expand(registry)


class EventReturnColumn(DwarfNumber):
    """The column that holds the saved PC of an interrupted context in the unwind description of an event handler.
    It names no register.
    """

    column: Literal["event_return_address"]

    def count(self, registry: Registry) -> int:
        return 1

    def owner(self, number: int, registry: Registry) -> str:
        return "the event return-address column"


class VendorNumbers(DwarfNumber):
    """vendor_numbers numbers from number on that vendor extensions give meanings."""

    vendor_numbers: int = Field(gt=0)

    def count(self, registry: Registry) -> int:
        return self.vendor_numbers

    def owner(self, number: int, registry: Registry) -> str:
        return "the vendor numbers"


class ControlRegisterNumbers(DwarfNumber):
    """The control registers: the number of each is number plus its selector. A number whose selector selects no
    control register is reserved.
    """

    control_registers: Literal["selector"]

    def count(self, registry: Registry) -> int:
        return 1 << ControlRegister.selector_bits

    def owner(self, number: int, registry: Registry) -> str:
        return "the control registers"


NumberEntry = RegisterNumber | RangeNumbers | EventReturnColumn | VendorNumbers | ControlRegisterNumbers


class DwarfNumbers(Entity):
    """The DWARF number of each register that has one. return_address is the CIE return-address register."""

    description: str
    return_address: Ref[Register]
    numbers: list[NumberEntry]

    def assigned(self, registry: Registry) -> list[tuple[int, Register]]:
        """Each number of a register and the register, in declaration order. Needs resolved references."""
        return [
            (entry.number + offset, register)
            for entry in self.numbers
            for offset, register in enumerate(entry.registers(registry))
        ]


class DwarfKind(DeclarationKind[object, DwarfNumbers]):
    def check(self, context: LoadContext, owner: object, numbers: DwarfNumbers) -> None:
        registry = context.registry
        spans = sorted(
            ((entry.number, entry.number + entry.count(registry) - 1, entry) for entry in numbers.numbers),
            key=lambda span: span[0],
        )
        for (_, last, before), (first, _, after) in zip(spans, spans[1:], strict=False):
            if first <= last:
                raise LoadError(
                    f"{numbers.path}: {first} is the number of {before.owner(first, registry)} and "
                    f"{after.owner(first, registry)}"
                )
        registers: set[str] = set()
        for _, register in numbers.assigned(registry):
            if register.path in registers:
                raise LoadError(f"{numbers.path}: {register.path} has two numbers")
            registers.add(register.path)
        if numbers.return_address.path not in registers:
            raise LoadError(f"{numbers.path}: the return-address register {numbers.return_address.path} has no number")


DWARF = DwarfKind("dwarf", "dwarf.yaml", DwarfNumbers)
