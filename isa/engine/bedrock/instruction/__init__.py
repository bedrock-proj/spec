"""Instruction: one instruction and its forms."""

from bedrock.declaration.tree.node.collection import CollectionNode
from bedrock.declaration.tree.node.declaration import DeclarationNode


class Instruction(DeclarationNode):
    file_name = "instruction.yaml"


class Instructions(CollectionNode):
    directory_name = "instructions"
    list_file = "instruction.yaml"
    element = Instruction
    addressed = True
