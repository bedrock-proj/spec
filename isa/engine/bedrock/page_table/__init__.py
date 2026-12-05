"""PageTable: the page-table levels, formats and descriptors."""

from bedrock.declaration.tree.node.declaration.file import FileDeclarationNode
from bedrock.declaration.unparsed import Unparsed


class PageTable(FileDeclarationNode[Unparsed]):
    file_name = "page_table.yaml"
