"""`header.yaml`: the values the ELF header of a Bedrock object takes."""

from collections.abc import Sequence

from bedrock.declaration.directory import DirectoryDeclaration
from bedrock.declaration.main import Declaration


class ElfHeaderMachineDeclaration(Declaration):
    """`e_machine`: the constant's name and its value."""

    name: str
    value: int


class ElfHeaderIdentificationDeclaration(Declaration):
    """The `e_ident` bytes, by the names of the ELF constants. An object takes one of the `EI_OSABI` values."""

    EI_CLASS: str
    EI_DATA: str
    EI_OSABI: Sequence[str]


class ElfHeaderDeclaration(DirectoryDeclaration):
    """The machine, the flags and the identification bytes."""

    FILE = "header.yaml"

    machine: ElfHeaderMachineDeclaration
    flags: int
    identification: ElfHeaderIdentificationDeclaration
