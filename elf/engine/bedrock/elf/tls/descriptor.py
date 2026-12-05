"""TlsDescriptor: the TLS descriptor and its call sequence."""

from bedrock.declaration.tree.node.declaration.file import FileDeclarationNode
from bedrock.declaration.unparsed import Unparsed


class TlsDescriptor(FileDeclarationNode[Unparsed]):
    file_name = "tlsdesc.yaml"
