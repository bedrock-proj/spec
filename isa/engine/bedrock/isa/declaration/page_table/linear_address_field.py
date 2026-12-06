"""A field of the linear address that paging translates."""

from typing import Literal

from bedrock.declaration.layout.field.letter import BitLayoutFieldLetter
from bedrock.declaration.main import Declaration


# Its own record, not a closing of the shared layout field: it has no `description` and none of the other keys (D22).
class PageTableLinearAddressBitLayoutFieldDeclaration(Declaration):
    """The sign bits, the index of a level (the field's name is the level's), or the offset in a leaf (D22)."""

    name: str
    letter: BitLayoutFieldLetter
    kind: Literal["index", "offset", "sign"]
