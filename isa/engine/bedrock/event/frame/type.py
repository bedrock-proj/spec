"""FrameType: an event frame payload, with its code and the frame slots it holds."""

from bedrock.declaration.tree.node.collection import CollectionNode
from bedrock.declaration.tree.node.declaration import DeclarationNode


class FrameType(DeclarationNode):
    file_name = "frame_type.yaml"


class FrameTypes(CollectionNode):
    directory_name = "frame_types"
    list_file = "frame_type.yaml"
    element = FrameType
    addressed = True
