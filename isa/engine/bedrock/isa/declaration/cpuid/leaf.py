"""`leaf.yaml`: one CPUID leaf of a CPUID class."""

from typing import Annotated

from bedrock.declaration.child import Child
from bedrock.declaration.directory import DirectoryDeclaration
from bedrock.declaration.latex_string import LatexString
from bedrock.isa.declaration.cpuid.index_collection import CpuidIndexCollectionDeclaration


class CpuidLeafDeclaration(DirectoryDeclaration):
    """A CPUID leaf, its number, and its indices, listed beside it when it has any."""

    FILE = "leaf.yaml"

    description: LatexString
    leaf: int
    indices: Annotated[CpuidIndexCollectionDeclaration | None, Child(".", optional=True)]
