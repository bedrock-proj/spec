"""Atomics: the native atomic primitives and the fetch RMW lowerings."""

from bedrock.declaration.tree.node.declaration.file import FileDeclarationNode
from bedrock.declaration.unparsed import Unparsed


class Atomics(FileDeclarationNode[Unparsed]):
    file_name = "atomics.yaml"
