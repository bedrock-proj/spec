"""TriggerSlot: the words of a debug trigger slot."""

from bedrock.declaration.tree.node.declaration.file import FileDeclarationNode
from bedrock.declaration.unparsed import Unparsed


class TriggerSlot(FileDeclarationNode[Unparsed]):
    file_name = "trigger_slot.yaml"
