"""An instruction of FP: FP forms and `fflags`."""

from bedrock.fp.declaration.instruction.float_flags import InstructionFloatFlagsDeclaration
from bedrock.fp.declaration.instruction.form.main import InstructionFormDeclaration
from bedrock.isa.declaration.instruction.main import GenericInstructionDeclaration


class InstructionDeclaration(GenericInstructionDeclaration[InstructionFormDeclaration]):
    """An instruction of FP."""

    fflags: InstructionFloatFlagsDeclaration | None = None
