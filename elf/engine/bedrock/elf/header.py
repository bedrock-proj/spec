"""Header: the ELF header values of Bedrock objects."""

from bedrock.declaration.tree.node.declaration.file import FileDeclarationNode
from bedrock.declaration.unparsed import Unparsed


class Header(FileDeclarationNode[Unparsed]):
    file_name = "header.yaml"
