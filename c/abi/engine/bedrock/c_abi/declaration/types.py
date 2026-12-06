"""`types.yaml`: the C types, their sizes, alignments and how a value of each returns."""

from collections.abc import Sequence

from bedrock.declaration.directory import DirectoryDeclaration
from bedrock.declaration.list_collection import ListCollection
from bedrock.declaration.main import Declaration
from bedrock.declaration.reference import SpecificationReferenceDeclaration


class CTypeDeclaration(Declaration):
    """A C type by its C spelling, the typedef names that are the same type, and its size, alignment and return
    class."""

    name: str
    aliases: Sequence[str] = ()
    bytes: int
    align: int
    return_class: SpecificationReferenceDeclaration


class CTypesDeclaration(DirectoryDeclaration):
    """The C types."""

    FILE = "types.yaml"

    types: ListCollection[CTypeDeclaration]
