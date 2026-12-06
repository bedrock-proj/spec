"""A page-table descriptor: one layout of an 8-byte page-table entry."""

from typing import Self

from pydantic import model_validator

from bedrock.declaration.latex_string import LatexString
from bedrock.declaration.layout.field.letter import BitLayoutFieldLetter
from bedrock.declaration.layout.field.main import BitLayoutFieldDeclaration
from bedrock.declaration.layout.main import BitLayoutDeclaration, GenericBitLayoutPatternDeclaration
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

    @model_validator(mode="after")
    def _names_are_fields_of_the_layout(self) -> Self:
        if not isinstance(self.layout, GenericBitLayoutPatternDeclaration):
            return self
        letters = {field.letter for field in self.layout.fields}
        names = {field.name for field in self.layout.fields}
        if self.selector.field not in letters:
            raise ValueError(f"selector field {self.selector.field!r} is not a field letter of the layout")
        for key, name in (("frame", self.frame), ("next_table", self.next_table)):
            if name is not None and name not in names:
                raise ValueError(f"{key} {name!r} is not a field name of the layout")
        return self
