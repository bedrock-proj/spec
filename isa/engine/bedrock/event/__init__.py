"""Event: one event of an event class."""

from bedrock.declaration.tree.node.declaration import DeclarationNode
from bedrock.event.error_code import EventErrorCode


class Event(DeclarationNode):
    file_name = "event.yaml"
    merges = True
    contents = (EventErrorCode,)
