"""The CPUID directory of a component."""

from bedrock.cpuid.classes import CpuidClasses
from bedrock.cpuid.index import CpuidIndices
from bedrock.declaration.tree.node.group import GroupNode


class CpuidDirectory(GroupNode):
    directory_name = "cpuid"
    contents = (
        CpuidClasses,
        CpuidIndices,
    )
