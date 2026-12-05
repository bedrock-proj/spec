"""Register: a register that is not a control register."""

from bedrock.declaration.tree.node.declaration import DeclarationNode


class Register(DeclarationNode):
    file_name = "register.yaml"
    merges = True
