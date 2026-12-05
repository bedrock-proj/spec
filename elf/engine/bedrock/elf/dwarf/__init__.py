"""DWARF register numbers (U-163): registers by path, a range numbered from its first number, and the numbers that
name no register. A number that no entry assigns is reserved. Each kind of entry is in its own module under number/.
"""

from __future__ import annotations

from dataclasses import dataclass

from pydantic import Field

from bedrock.declaration.entity import Entity
from bedrock.declaration.error import LoadError
from bedrock.declaration.kind import Kind
from bedrock.declaration.reference import Ref
from bedrock.elf.dwarf.number import DwarfNumber
from bedrock.elf.dwarf.number.column import EventReturnColumn
from bedrock.elf.dwarf.number.control_register import ControlRegisterNumbers
from bedrock.elf.dwarf.number.register.range import RangeNumbers
from bedrock.elf.dwarf.number.register.single import RegisterNumber
from bedrock.elf.dwarf.number.vendor import VendorNumbers
from bedrock.elf.dwarf.reserved import ReservedNumbers
from bedrock.register import Register
from bedrock.specification import Isa

type NumberEntry = RegisterNumber | RangeNumbers | EventReturnColumn | VendorNumbers | ControlRegisterNumbers


@dataclass(frozen=True)
class DwarfRow:
    """A row of the number table: the first and the last number (none for every number from first on), the entry that
    assigns them or the reserved numbers, its registers, and whether the CIE return-address register is one of them.
    """

    first: int
    last: int | None
    entry: DwarfNumber | ReservedNumbers
    registers: tuple[Register, ...] = ()
    return_address: bool = False


class DwarfNumbers(Entity):
    """The DWARF number of each register that has one. return_address is the CIE return-address register."""

    return_address: Ref[Register]
    numbers: tuple[NumberEntry, ...] = Field(min_length=1)

    def assigned(self, isa: Isa) -> tuple[tuple[int, Register], ...]:
        """Each number of a register and the register, in declaration order. Needs resolved references."""
        return tuple(
            (entry.number + offset, register)
            for entry in self.numbers
            for offset, register in enumerate(entry.registers(isa))
        )

    def rows(self, isa: Isa) -> tuple[DwarfRow, ...]:
        """The rows of the number table in number order: each entry, the reserved numbers between entries, and the
        reserved numbers after the last. Needs resolved references.
        """
        rows: list[DwarfRow] = []
        following = 0
        for entry in sorted(self.numbers, key=lambda entry: entry.number):
            if entry.number > following:
                rows.append(DwarfRow(following, entry.number - 1, ReservedNumbers()))
            registers = entry.registers(isa)
            last = entry.number + entry.count(isa) - 1
            return_address = any(register is self.return_address.target for register in registers)
            rows.append(DwarfRow(entry.number, last, entry, registers, return_address))
            following = last + 1
        rows.append(DwarfRow(following, None, ReservedNumbers()))
        return tuple(rows)

    def check(self, isa: Isa) -> None:
        """No number and no register is assigned twice, and the return-address register has a number. Needs resolved
        references.
        """
        spans = sorted(
            ((entry.number, entry.number + entry.count(isa) - 1, entry) for entry in self.numbers),
            key=lambda span: span[0],
        )
        for (_, last, before), (first, _, after) in zip(spans, spans[1:], strict=False):
            if first <= last:
                raise LoadError(
                    f"{first} is the number of {before.owner(first, isa)} and {after.owner(first, isa)}",
                    path=str(self.path),
                )
        registers: set[str] = set()
        for _, register in self.assigned(isa):
            if str(register.path) in registers:
                raise LoadError(f"{register.path} has two numbers", path=str(self.path))
            registers.add(str(register.path))
        if str(self.return_address.path) not in registers:
            raise LoadError(
                f"the return-address register {self.return_address.path} has no number", path=str(self.path)
            )


DWARF: Kind[DwarfNumbers] = Kind(model=DwarfNumbers, file="dwarf.yaml", required=True)
