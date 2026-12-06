"""`page_table.yaml`: the paging formats, the linear address they translate and the descriptors of a walk."""

from collections.abc import Mapping

from bedrock.declaration.layout.main import BitLayoutDeclaration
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


class PageTableDeclaration(Declaration):
    """The root register field, the linear address of the widest format, the formats and the descriptors."""

    root: SpecificationReferenceDeclaration
    linear_address: BitLayoutDeclaration[PageTableLinearAddressBitLayoutFieldDeclaration]
    formats: ListCollection[PageTableFormatDeclaration]
    descriptors: Mapping[str, PageTableDescriptorDeclaration]
