"""LandingInstructions: the instructions that pass the CFI landing check."""

from bedrock.declaration.tree.node.declaration.file import FileDeclarationNode


class LandingInstructions(FileDeclarationNode):
    file_name = "landing.yaml"
