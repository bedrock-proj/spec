"""`flags`: the flags of a flags register that an instruction reads and writes."""

from collections.abc import Mapping, Sequence
from typing import Generic, Literal, TypeVar

from bedrock.declaration.main import Declaration
from bedrock.isa.declaration.instruction.flags.condition import InstructionFlagsConditionDeclaration

WordT = TypeVar("WordT", covariant=True)


# `flags` and FP `fflags` have one shape and differ in the words that say how a flag is written.
class GenericInstructionFlagsDeclaration(Declaration, Generic[WordT]):  # noqa: UP046
    """The flags the instruction reads, by name or by its condition operand, and how it writes each flag it writes.

    A name is a field of the register whose role is this flags register.
    """

    read: Sequence[str] | InstructionFlagsConditionDeclaration = ()
    write: Mapping[str, WordT] = {}


class InstructionFlagsDeclaration(GenericInstructionFlagsDeclaration[Literal["computed", "copied", "zero"]]):
    """The integer flags."""
