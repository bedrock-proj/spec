"""ErrorCode: the layout of an event's error code, shared or of one event."""

from bedrock.declaration.tree.node.collection import CollectionNode
from bedrock.declaration.tree.node.declaration import DeclarationNode
from bedrock.declaration.tree.node.declaration.file import FileDeclarationNode
from bedrock.declaration.unparsed import Unparsed


class ErrorCode(DeclarationNode[Unparsed]):
    file_name = "error_code.yaml"


class ErrorCodes(CollectionNode):
    directory_name = "error_codes"
    list_file = "error_code.yaml"
    element = ErrorCode
    addressed = True


class EventErrorCode(FileDeclarationNode[Unparsed]):
    """The error code that sits in the directory of the one event that has it."""

    file_name = "error_code.yaml"
