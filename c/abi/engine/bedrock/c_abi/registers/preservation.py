"""Preservation: which registers a call preserves."""

from bedrock.declaration.tree.node.declaration.file import FileDeclarationNode
from bedrock.declaration.unparsed import Unparsed


class Preservation(FileDeclarationNode[Unparsed]):
    file_name = "preservation.yaml"
