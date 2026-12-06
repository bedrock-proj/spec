"""`dwarf.yaml`: the DWARF register numbering and the return address column."""

from collections.abc import Sequence

from bedrock.declaration.main import Declaration
from bedrock.declaration.reference import SpecificationReferenceDeclaration
from bedrock.elf.declaration.dwarf.number.main import DwarfNumberDeclaration


class DwarfDeclaration(Declaration):
    """The register the return address column stands for, and the numbering in order."""

    return_address: SpecificationReferenceDeclaration
    numbers: Sequence[DwarfNumberDeclaration]
