"""Properties: the program properties that a Bedrock object can carry."""

from bedrock.declaration.tree.node.declaration.file import FileDeclarationNode
from bedrock.declaration.unparsed import Unparsed


class Properties(FileDeclarationNode[Unparsed]):
    file_name = "properties.yaml"
