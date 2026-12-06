"""`instruction.yaml` of VECTORFP: the base keys and FP's `fflags`, with VECTORFP's forms."""

from bedrock.fp.declaration.instruction.float_flags import InstructionFloatFlagsDeclaration
from bedrock.isa.declaration.instruction.main import GenericInstructionDeclaration
from bedrock.vectorfp.declaration.instruction.form.main import InstructionFormDeclaration


class InstructionDeclaration(GenericInstructionDeclaration[InstructionFormDeclaration]):
    """A VECTORFP instruction, which may read and write the floating-point flags."""

    fflags: InstructionFloatFlagsDeclaration | None = None
