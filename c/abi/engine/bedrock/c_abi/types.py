"""Types: the C types and their sizes."""

from bedrock.declaration.tree.node.declaration.file import FileDeclarationNode
from bedrock.declaration.unparsed import Unparsed


class Types(FileDeclarationNode[Unparsed]):
    file_name = "types.yaml"
