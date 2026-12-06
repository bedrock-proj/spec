"""An address term from the register a field of the EA form selects."""

from typing import Literal

from bedrock.declaration.layout.field.letter import BitLayoutFieldLetter
from bedrock.declaration.main import Declaration


class EaFormAddressFieldTermDeclaration(Declaration):
    """A term from the register a field of the form selects, by its letter, and how the access updates that register."""

    field: BitLayoutFieldLetter
    update: Literal["post_inc", "pre_dec"] | None = None
