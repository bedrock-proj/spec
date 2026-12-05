"""Form: one effective-address form of a profile."""

from bedrock.declaration.tree.node.collection import CollectionNode
from bedrock.declaration.tree.node.declaration import DeclarationNode
from bedrock.declaration.unparsed import Unparsed


class Form(DeclarationNode[Unparsed]):
    file_name = "form.yaml"


class Forms(CollectionNode):
    directory_name = "forms"
    list_file = "form.yaml"
    element = Form
    addressed = False
