"""Register: a register that is not a control register."""

from bedrock.declaration.tree.node.declaration import DeclarationNode
from bedrock.declaration.unparsed import Unparsed


class Register(DeclarationNode[Unparsed]):
    file_name = "register.yaml"
    merges = True
