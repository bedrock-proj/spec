"""A field of the linear address that paging translates."""

from typing import Literal

from bedrock.declaration.layout.field.main import BitLayoutFieldDeclaration


class PageTableLinearAddressBitLayoutFieldDeclaration(BitLayoutFieldDeclaration):
    """The sign bits, the index of a level (the field's name is the level's), or the offset in a leaf."""

    kind: Literal["sign", "index", "offset"]
