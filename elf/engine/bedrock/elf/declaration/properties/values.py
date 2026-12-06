"""A program property whose value is one of named values."""

from collections.abc import Sequence
from typing import Literal

from bedrock.declaration.latex_string import LatexString
from bedrock.declaration.main import Declaration
from bedrock.declaration.named_value import NamedValueDeclaration


class ProgramPropertyValuesDeclaration(Declaration):
    """A property that takes one of `values`. Linking requires every input to have the same value."""

    name: str
    type: int
    merge: Literal["equal"]
    description: LatexString
    values: Sequence[NamedValueDeclaration]
