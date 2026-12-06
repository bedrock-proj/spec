"""`leaf.yaml`: one CPUID leaf of a CPUID class."""

from bedrock.declaration.latex_string import LatexString
from bedrock.declaration.main import Declaration


class CpuidLeafDeclaration(Declaration):
    """A CPUID leaf and its number."""

    description: LatexString
    leaf: int
