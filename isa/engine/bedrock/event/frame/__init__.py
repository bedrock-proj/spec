"""Frame: the event frame that the processor writes on event entry."""

from bedrock.declaration.tree.node.declaration.file import FileDeclarationNode
from bedrock.declaration.unparsed import Unparsed


class Frame(FileDeclarationNode[Unparsed]):
    file_name = "frame.yaml"
    merges = True
