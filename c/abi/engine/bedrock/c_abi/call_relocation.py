"""CallRelocation: the relocations of a C call."""

from bedrock.declaration.tree.node.declaration.file import FileDeclarationNode
from bedrock.declaration.unparsed import Unparsed


class CallRelocation(FileDeclarationNode[Unparsed]):
    file_name = "call_relocation.yaml"
