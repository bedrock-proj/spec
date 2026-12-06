"""A field of a layout: the bits its letter marks in the pattern."""

from bedrock.declaration.layout.field.letter import BitLayoutFieldLetter
from bedrock.declaration.main import Declaration


class BitLayoutFieldDeclaration(Declaration):
    """The keys every layout field has. Most contexts describe their fields and subclass the described field."""

    name: str
    letter: BitLayoutFieldLetter
