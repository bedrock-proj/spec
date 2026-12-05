"""OpcodeSpace: the opcode spaces and the classed spaces."""

from bedrock.declaration.tree.node.declaration.file import FileDeclarationNode
from bedrock.declaration.unparsed import Unparsed


class OpcodeSpace(FileDeclarationNode[Unparsed]):
    file_name = "opcode_space.yaml"
