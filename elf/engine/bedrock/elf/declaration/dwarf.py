"""`dwarf.yaml`: the DWARF register numbering and the return address column."""

from collections.abc import Sequence
from typing import Literal

from bedrock.declaration.directory import DirectoryDeclaration
from bedrock.declaration.main import Declaration
from bedrock.declaration.reference import SpecificationReferenceDeclaration
from bedrock.declaration.reference_set.main import SpecificationReferenceSetDeclaration


class DwarfNumberDeclaration(Declaration):
    """The first number of a run and what the run stands for: `registers` in order, a `column` of the call frame table
    that is not a register, the control registers by their selectors, or `vendor_numbers` numbers left to a vendor."""

    number: int
    registers: SpecificationReferenceSetDeclaration | None = None
    column: Literal["event_return_address"] | None = None
    control_registers: Literal["selector"] | None = None
    vendor_numbers: int | None = None


class DwarfDeclaration(DirectoryDeclaration):
    """The register the return address column stands for, and the numbering in order."""

    FILE = "dwarf.yaml"

    return_address: SpecificationReferenceDeclaration
    numbers: Sequence[DwarfNumberDeclaration]
