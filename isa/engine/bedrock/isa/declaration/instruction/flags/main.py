"""`flags`: the flags of a flags register that an instruction reads and writes."""

from collections.abc import Mapping, Sequence
from typing import Generic, Literal, TypeVar

from bedrock.declaration.main import Declaration
from bedrock.isa.declaration.instruction.flags.condition import InstructionFlagsConditionDeclaration

WordT = TypeVar("WordT", covariant=True)


# A module whose flags register writes its flags its own ways (FP `fflags`) closes this frame with its words.
class GenericInstructionFlagsDeclaration(Declaration, Generic[WordT]):  # noqa: UP046
    """The flags the instruction reads, by name or by its condition operand, and how it writes each flag it writes.

    A name is a field of the register whose role is the flags register.
    """

    read: Sequence[str] | InstructionFlagsConditionDeclaration = ()
    write: Mapping[str, WordT] = {}


class InstructionFlagsDeclaration(GenericInstructionFlagsDeclaration[Literal["computed", "copied", "zero"]]):
    """The integer flags."""
