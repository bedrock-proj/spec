"""Tls: the thread-local storage models and their relocation families."""

from bedrock.declaration.tree.node.declaration.file import FileDeclarationNode
from bedrock.declaration.unparsed import Unparsed


class Tls(FileDeclarationNode[Unparsed]):
    file_name = "tls.yaml"
