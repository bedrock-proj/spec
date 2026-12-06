"""`got.yaml`: the global offset table."""

from collections.abc import Sequence

from bedrock.declaration.assembly_string import AssemblyString
from bedrock.declaration.directory import DirectoryDeclaration
from bedrock.declaration.list_collection import ListCollection
from bedrock.declaration.main import Declaration
from bedrock.elf.declaration.table_slot import TableSlotDeclaration


class GotRelaxationDeclaration(Declaration):
    """A code sequence that loads through the GOT and the sequence a linker may put in its place."""

    original: AssemblyString
    relaxed: AssemblyString


class GotDeclaration(DirectoryDeclaration):
    """The GOT's alignment, its reserved slots and the relaxations of the code that reads it."""

    FILE = "got.yaml"

    align: int
    slots: ListCollection[TableSlotDeclaration]
    relaxations: Sequence[GotRelaxationDeclaration]
