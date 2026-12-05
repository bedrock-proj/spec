"""CAbi: the C ABI specification `c/abi/`, and the directory `c/` that holds it."""

from bedrock.c_abi.atomic import Atomics
from bedrock.c_abi.call_relocation import CallRelocation
from bedrock.c_abi.helper import Helpers
from bedrock.c_abi.memory_order import MemoryOrders
from bedrock.c_abi.registers import RegistersDirectory
from bedrock.c_abi.stack import Stack
from bedrock.c_abi.types import Types
from bedrock.declaration.tree.node.group import GroupNode
from bedrock.elf.specification import ElfAbi


class CAbi(GroupNode):
    directory_name = "abi"
    contents = (
        Helpers,
        RegistersDirectory,
        Atomics,
        CallRelocation,
        MemoryOrders,
        Stack,
        Types,
    )


class CDirectory(GroupNode):
    directory_name = "c"
    owns_contents = True
    requires = (ElfAbi,)
    contents = (CAbi,)
