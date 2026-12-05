"""ControlRegister: a register that RDCR and WRCR reach by selector."""

from bedrock.declaration.tree.node.collection import CollectionNode
from bedrock.declaration.tree.node.declaration import DeclarationNode
from bedrock.declaration.unparsed import Unparsed


class ControlRegister(DeclarationNode[Unparsed]):
    file_name = "control_register.yaml"
    merges = True


class ControlRegisters(CollectionNode):
    directory_name = "control_registers"
    list_file = "control_register.yaml"
    element = ControlRegister
    addressed = True
