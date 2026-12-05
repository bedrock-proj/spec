"""Got: the reserved slots and relaxations of the global offset table."""

from bedrock.declaration.tree.node.declaration.file import FileDeclarationNode
from bedrock.declaration.unparsed import Unparsed


class Got(FileDeclarationNode[Unparsed]):
    file_name = "got.yaml"
