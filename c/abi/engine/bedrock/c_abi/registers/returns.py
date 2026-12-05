"""ReturnRegisters: the registers that return C values."""

from bedrock.declaration.tree.node.declaration.file import FileDeclarationNode
from bedrock.declaration.unparsed import Unparsed


class ReturnRegisters(FileDeclarationNode[Unparsed]):
    file_name = "return.yaml"
