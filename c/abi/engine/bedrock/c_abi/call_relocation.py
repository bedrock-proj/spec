"""CallRelocation: the relocations of a C call."""

from bedrock.declaration.tree.node.declaration.file import FileDeclarationNode


class CallRelocation(FileDeclarationNode):
    file_name = "call_relocation.yaml"
