"""`instruction.yaml` of FP, and of a module that builds on FP: the base keys and `fflags`."""

from bedrock.fp.declaration.instruction.float_flags import InstructionFloatFlagsDeclaration
from bedrock.fp.declaration.instruction.form.main import InstructionFormDeclaration
from bedrock.isa.declaration.instruction.main import GenericInstructionDeclaration


class InstructionDeclaration(GenericInstructionDeclaration[InstructionFormDeclaration]):
    """An instruction that may read and write the floating-point flags."""

    fflags: InstructionFloatFlagsDeclaration | None = None
