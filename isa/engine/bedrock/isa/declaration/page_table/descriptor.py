"""A page-table descriptor: one layout of an 8-byte page-table entry."""

from bedrock.declaration.latex_string import LatexString
from bedrock.declaration.layout.field.letter import BitLayoutFieldLetter
from bedrock.declaration.layout.field.main import BitLayoutFieldDeclaration
from bedrock.declaration.layout.main import BitLayoutDeclaration
from bedrock.declaration.main import Declaration


class PageTableDescriptorSelectorDeclaration(Declaration):
    """The field of the descriptor's own layout, by its letter, and the value that selects this layout."""

    field: BitLayoutFieldLetter
    value: int


class PageTableDescriptorDeclaration(Declaration):
    """A descriptor layout. `frame` names the field that ends the walk, `next_table` the field that continues it."""

    title: LatexString
    description: LatexString
    layout: BitLayoutDeclaration[BitLayoutFieldDeclaration]
    selector: PageTableDescriptorSelectorDeclaration
    frame: str | None = None
    next_table: str | None = None
