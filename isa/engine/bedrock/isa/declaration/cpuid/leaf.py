"""`leaf.yaml`: one CPUID leaf of a CPUID class."""

from bedrock.declaration.directory import DirectoryDeclaration
from bedrock.declaration.latex_string import LatexString


class CpuidLeafDeclaration(DirectoryDeclaration):
    """A CPUID leaf and its number."""

    FILE = "leaf.yaml"

    description: LatexString
    leaf: int
