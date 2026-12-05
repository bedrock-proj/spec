"""Sizes: the operand sizes of a component and their sets."""

from bedrock.declaration.tree.node.declaration.file import FileDeclarationNode
from bedrock.declaration.unparsed import Unparsed


class Sizes(FileDeclarationNode[Unparsed]):
    file_name = "size.yaml"
