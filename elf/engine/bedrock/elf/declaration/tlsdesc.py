"""`tlsdesc.yaml`: the TLS descriptor and the code that calls it."""

from collections.abc import Sequence

from bedrock.declaration.assembly_string import AssemblyString
from bedrock.declaration.directory import DirectoryDeclaration
from bedrock.declaration.list_collection import ListCollection
from bedrock.declaration.main import Declaration
from bedrock.declaration.reference import SpecificationReferenceDeclaration
from bedrock.elf.declaration.table_slot import TableSlotDeclaration


class TlsDescriptorCallDeclaration(Declaration):
    """The call through the descriptor and the relocation that marks it."""

    assembly: AssemblyString
    relocation: SpecificationReferenceDeclaration


class TlsDescriptorCodeSequenceDeclaration(Declaration):
    """Code that finds a variable through a descriptor, and the code a linker may put in its place."""

    descriptor: AssemblyString
    call: TlsDescriptorCallDeclaration
    relaxed: AssemblyString


class TlsDescriptorDeclaration(DirectoryDeclaration):
    """The descriptor's alignment, its slots and the code sequences that use it."""

    FILE = "tlsdesc.yaml"

    align: int
    slots: ListCollection[TableSlotDeclaration]
    sequences: Sequence[TlsDescriptorCodeSequenceDeclaration]
