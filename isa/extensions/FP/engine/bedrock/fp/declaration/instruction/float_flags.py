"""`fflags`: the floating-point exception flags an instruction reads and writes."""

from typing import Literal

from bedrock.isa.declaration.instruction.flags.main import GenericInstructionFlagsDeclaration


class InstructionFloatFlagsDeclaration(GenericInstructionFlagsDeclaration[Literal["accrued", "computed", "copied"]]):
    """The floating-point flags: names are fields of the register whose role is `fflags` (D10)."""
