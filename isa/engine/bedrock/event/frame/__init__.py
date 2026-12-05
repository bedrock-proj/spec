"""Frame: the event frame that the processor writes on event entry."""

from bedrock.declaration.tree.node.declaration.file import FileDeclarationNode


class Frame(FileDeclarationNode):
    file_name = "frame.yaml"
    merges = True
