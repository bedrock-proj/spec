"""The check of `fflags` (D10), which FP and the extensions whose instructions take FP's `fflags` run."""

from collections.abc import Iterator, Mapping

from bedrock.fp.declaration.instruction.float_flags import InstructionFloatFlagsDeclaration
from bedrock.isa.node.instruction.main import InstructionNode
from bedrock.isa.node.module.main import ModuleNode
from bedrock.node.failure import NodeFailure
from bedrock.node.tree import SpecificationTree


def check_float_flags(
    flags: Mapping[str, InstructionFloatFlagsDeclaration | None],
    instructions: Mapping[str, InstructionNode],
    tree: SpecificationTree,
) -> Iterator[NodeFailure]:
    """The names each instruction's `fflags` reads and writes, by the instruction's name in `flags`, are fields of the
    register whose role is `fflags` (D10). `instructions` are the instructions' nodes by the same names."""
    root = tree.find_root("isa", ModuleNode)
    for name, instruction_flags in flags.items():
        if instruction_flags is not None:
            yield from root.check_flags(instructions[name], instruction_flags, "fflags", tree)
