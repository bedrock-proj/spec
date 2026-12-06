"""`page_table.yaml`: the paging formats, the linear address they translate and the descriptors of a walk."""

from collections.abc import Mapping
from typing import Self

from pydantic import model_validator

from bedrock.declaration.directory import DirectoryDeclaration
from bedrock.declaration.layout.main import BitLayoutDeclaration, GenericBitLayoutPatternDeclaration
from bedrock.declaration.list_collection import ListCollection
from bedrock.declaration.main import Declaration
from bedrock.declaration.reference import SpecificationReferenceDeclaration
from bedrock.isa.declaration.page_table.descriptor import PageTableDescriptorDeclaration
from bedrock.isa.declaration.page_table.linear_address_field import PageTableLinearAddressBitLayoutFieldDeclaration


class PageTableFormatDeclaration(Declaration):
    """A paging format: the value that selects it and the level of its root table object.

    The index bits of the levels above the root are sign bits in this format.
    """

    name: str
    selector: SpecificationReferenceDeclaration
    root_level: str


class PageTableDeclaration(DirectoryDeclaration):
    """The root register field, the linear address of the widest format, the formats and the descriptors."""

    FILE = "page_table.yaml"

    root: SpecificationReferenceDeclaration
    linear_address: BitLayoutDeclaration[PageTableLinearAddressBitLayoutFieldDeclaration]
    formats: ListCollection[PageTableFormatDeclaration]
    descriptors: Mapping[str, PageTableDescriptorDeclaration]

    @model_validator(mode="after")
    def _root_levels_are_index_fields(self) -> Self:
        if not isinstance(self.linear_address, GenericBitLayoutPatternDeclaration):
            return self
        levels = {field.name for field in self.linear_address.fields if field.kind == "index"}
        for format_ in self.formats:
            if format_.root_level not in levels:
                raise ValueError(
                    f"format {format_.name!r} root level {format_.root_level!r} is not an index field of the address"
                )
        return self
