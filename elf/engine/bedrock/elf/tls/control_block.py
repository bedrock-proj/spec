"""ThreadControlBlock: the thread control block."""

from bedrock.declaration.tree.node.declaration.file import FileDeclarationNode
from bedrock.declaration.unparsed import Unparsed


class ThreadControlBlock(FileDeclarationNode[Unparsed]):
    file_name = "tcb.yaml"
