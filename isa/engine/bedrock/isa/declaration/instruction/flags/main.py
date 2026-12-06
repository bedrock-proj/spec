"""`flags`: the flags of a flags register that an instruction reads and writes."""

from collections.abc import Mapping, Sequence
from typing import Annotated, Generic, Literal, TypeVar

from pydantic import Discriminator, Tag

from bedrock.declaration.main import Declaration
from bedrock.isa.declaration.instruction.flags.condition import InstructionFlagsConditionDeclaration

WordT = TypeVar("WordT", covariant=True)


def _read(value: object) -> str:
    return "condition" if isinstance(value, Mapping | InstructionFlagsConditionDeclaration) else "names"


# `flags` and FP `fflags` have one shape and differ in the words that say how a flag is written.
class GenericInstructionFlagsDeclaration(Declaration, Generic[WordT]):  # noqa: UP046
    """The flags the instruction reads, by name or by its condition operand, and how it writes each flag it writes.

    A name is a field of the register whose role is this flags register.
    """

    # YAML writes the names as a list and the condition as a mapping.
    read: Annotated[
        Annotated[Sequence[str], Tag("names")] | Annotated[InstructionFlagsConditionDeclaration, Tag("condition")],
        Discriminator(_read),
    ] = ()
    write: Mapping[str, WordT] = {}


class InstructionFlagsDeclaration(GenericInstructionFlagsDeclaration[Literal["computed", "copied", "zero"]]):
    """The integer flags."""
