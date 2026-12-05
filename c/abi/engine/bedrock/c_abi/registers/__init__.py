"""The register convention directory `c/abi/registers/`."""

from bedrock.c_abi.registers.preservation import Preservation
from bedrock.c_abi.registers.returns import ReturnRegisters
from bedrock.declaration.tree.node.group import GroupNode


class RegistersDirectory(GroupNode):
    directory_name = "registers"
    contents = (
        Preservation,
        ReturnRegisters,
    )
