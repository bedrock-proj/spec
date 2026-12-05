"""Dwarf: the DWARF register numbers."""

from bedrock.declaration.tree.node.declaration.file import FileDeclarationNode
from bedrock.declaration.unparsed import Unparsed


class Dwarf(FileDeclarationNode[Unparsed]):
    file_name = "dwarf.yaml"
