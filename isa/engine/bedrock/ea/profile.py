"""Profile: an effective-address profile and its forms."""

from bedrock.declaration.tree.node.collection import CollectionNode
from bedrock.declaration.tree.node.declaration import DeclarationNode
from bedrock.declaration.unparsed import Unparsed
from bedrock.ea.form import Forms


class Profile(DeclarationNode[Unparsed]):
    file_name = "profile.yaml"
    contents = (Forms,)


class Profiles(CollectionNode):
    directory_name = "ea"
    list_file = "profile.yaml"
    element = Profile
    addressed = True
