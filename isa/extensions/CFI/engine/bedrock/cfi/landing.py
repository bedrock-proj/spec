"""LandingInstructions: the instructions that pass the CFI landing check."""

from bedrock.declaration.tree.node.declaration.file import FileDeclarationNode
from bedrock.declaration.unparsed import Unparsed


class LandingInstructions(FileDeclarationNode[Unparsed]):
    file_name = "landing.yaml"
