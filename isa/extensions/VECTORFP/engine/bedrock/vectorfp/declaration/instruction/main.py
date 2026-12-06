"""An instruction of VECTORFP: VECTORFP forms and FP `fflags`."""

from bedrock.fp.declaration.instruction.float_flags import InstructionFloatFlagsDeclaration
from bedrock.isa.declaration.instruction.main import GenericInstructionDeclaration
from bedrock.vectorfp.declaration.instruction.form.main import InstructionFormDeclaration


# A closed class cannot widen its form type, so VECTORFP closes the frame itself and writes FP's `fflags` again.
class InstructionDeclaration(GenericInstructionDeclaration[InstructionFormDeclaration]):
    """An instruction of VECTORFP."""

    fflags: InstructionFloatFlagsDeclaration | None = None
