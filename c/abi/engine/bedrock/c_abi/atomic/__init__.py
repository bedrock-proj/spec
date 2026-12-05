"""Atomics: the native atomic primitives and the fetch RMW lowerings."""

from bedrock.declaration.tree.node.declaration.file import FileDeclarationNode


class Atomics(FileDeclarationNode):
    file_name = "atomics.yaml"
