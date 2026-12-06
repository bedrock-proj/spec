"""One named value of an enumeration."""

from bedrock.declaration.latex_string import LatexString
from bedrock.declaration.main import Declaration


class NamedValueDeclaration(Declaration):
    """A value with the name that stands for it."""

    name: str
    value: int
    description: LatexString
