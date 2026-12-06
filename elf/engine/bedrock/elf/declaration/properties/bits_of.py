"""A program property whose bits are those of another property."""

from typing import Literal

from bedrock.declaration.latex_string import LatexString
from bedrock.declaration.main import Declaration


class ProgramPropertyBitsOfDeclaration(Declaration):
    """A property with the bits of the property `bits_of` names. Linking merges the inputs' values by `merge`."""

    name: str
    type: int
    merge: Literal["or_and"]
    description: LatexString
    bits_of: str
