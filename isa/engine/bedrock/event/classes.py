"""EventClass: an event class and its events."""

from bedrock.declaration.tree.node.collection import CollectionNode
from bedrock.declaration.tree.node.declaration import DeclarationNode
from bedrock.declaration.tree.node.element_list import ElementListMixin
from bedrock.declaration.unparsed import Unparsed
from bedrock.event import Event


class EventClass(ElementListMixin, DeclarationNode[Unparsed]):
    """A class declares itself in `class.yaml` and lists its events in `event.yaml` beside it."""

    file_name = "class.yaml"
    merges = True
    list_file = "event.yaml"
    element = Event


class EventClasses(CollectionNode):
    directory_name = "classes"
    list_file = "class.yaml"
    element = EventClass
    addressed = True
