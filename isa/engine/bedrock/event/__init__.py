"""Event: one event of an event class."""

from bedrock.declaration.tree.node.declaration import DeclarationNode
from bedrock.declaration.unparsed import Unparsed
from bedrock.event.error_code import EventErrorCode


class Event(DeclarationNode[Unparsed]):
    file_name = "event.yaml"
    merges = True
    contents = (EventErrorCode,)
