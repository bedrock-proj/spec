"""Stack: the C stack layout."""

from bedrock.declaration.tree.node.declaration.file import FileDeclarationNode
from bedrock.declaration.unparsed import Unparsed


class Stack(FileDeclarationNode[Unparsed]):
    file_name = "stack.yaml"
