"""`class.yaml` under `cpuid/`: one CPUID class."""

from bedrock.declaration.directory import DirectoryDeclaration
from bedrock.declaration.latex_string import LatexString


class CpuidClassDeclaration(DirectoryDeclaration):
    """A CPUID class and its value."""

    FILE = "class.yaml"

    value: int
    description: LatexString
