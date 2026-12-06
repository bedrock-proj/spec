"""`fflags`: the flags of the floating-point flags register that an instruction reads and writes."""

from typing import Literal

from bedrock.isa.declaration.instruction.flags.main import GenericInstructionFlagsDeclaration


class InstructionFloatFlagsDeclaration(GenericInstructionFlagsDeclaration[Literal["accrued", "computed", "copied"]]):
    """The floating-point flags. A name is a field of the register whose role is the floating-point flags register."""
