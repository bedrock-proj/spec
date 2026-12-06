"""A program property bit that says the object has a feature."""

from bedrock.declaration.latex_string import LatexString
from bedrock.declaration.main import Declaration


class ProgramPropertyFeatureBitDeclaration(Declaration):
    """A bit that says the object has a feature."""

    name: str
    bit: int
    description: LatexString
