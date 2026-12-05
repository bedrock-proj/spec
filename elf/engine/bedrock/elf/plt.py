"""Plt: the procedure linkage table entries."""

from bedrock.declaration.tree.node.declaration.file import FileDeclarationNode
from bedrock.declaration.unparsed import Unparsed


class Plt(FileDeclarationNode[Unparsed]):
    file_name = "plt.yaml"
