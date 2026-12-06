"""`class.yaml` under `cpuid/`: one CPUID class."""

from typing import Annotated

from bedrock.declaration.child import Child
from bedrock.declaration.directory import DirectoryDeclaration
from bedrock.declaration.latex_string import LatexString
from bedrock.isa.declaration.cpuid.leaf_collection import CpuidLeafCollectionDeclaration


class CpuidClassDeclaration(DirectoryDeclaration):
    """A CPUID class, its value, and its leaves, listed beside it."""

    FILE = "class.yaml"

    value: int
    description: LatexString
    leaves: Annotated[CpuidLeafCollectionDeclaration, Child(".")]
