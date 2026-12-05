"""RegisterGroup: a titled group of registers of one width, and the collection of groups in a component."""

from bedrock.declaration.tree.node.collection import CollectionNode
from bedrock.declaration.tree.node.declaration import DeclarationNode
from bedrock.declaration.tree.node.element_list import ElementListMixin
from bedrock.declaration.unparsed import Unparsed
from bedrock.layout.format import Formats
from bedrock.register import Register


class RegisterGroup(ElementListMixin, DeclarationNode[Unparsed]):
    """A group declares itself in `group.yaml` and lists its registers in `register.yaml` beside it."""

    file_name = "group.yaml"
    merges = True
    list_file = "register.yaml"
    element = Register


class RegisterGroups(CollectionNode):
    directory_name = "registers"
    list_file = "register.yaml"
    element = RegisterGroup
    addressed = True
    contents = (Formats,)
