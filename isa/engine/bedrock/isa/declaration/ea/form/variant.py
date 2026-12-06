"""An encoding of an EA form."""

from bedrock.declaration.bit_string import BitString
from bedrock.declaration.main import Declaration


class EaFormVariantDeclaration(Declaration):
    """The descriptor bits that select the form. Its letters are the form's fields."""

    encoding: BitString
