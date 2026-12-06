"""`class.yaml` under `cpuid/`: one CPUID class."""

from bedrock.declaration.latex_string import LatexString
from bedrock.declaration.main import Declaration


class CpuidClassDeclaration(Declaration):
    """A CPUID class and its value."""

    value: int
    description: LatexString
