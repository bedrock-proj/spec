"""A form of an FP instruction: the base fixed kinds, and the base payload kinds with the floating-point constant."""

from typing import Annotated

from pydantic import Field

from bedrock.fp.declaration.instruction.form.payload.float_constant import (
    InstructionFormFloatConstantPayloadOperandDeclaration,
)
from bedrock.isa.declaration.instruction.form.fixed.next_instruction import (
    InstructionFormNextInstructionFixedOperandDeclaration,
)
from bedrock.isa.declaration.instruction.form.fixed.register import InstructionFormRegisterFixedOperandDeclaration
from bedrock.isa.declaration.instruction.form.fixed.size import InstructionFormSizeFixedOperandDeclaration
from bedrock.isa.declaration.instruction.form.fixed.value import InstructionFormValueFixedOperandDeclaration
from bedrock.isa.declaration.instruction.form.main import GenericInstructionFormDeclaration
from bedrock.isa.declaration.instruction.form.payload.control_register import (
    InstructionFormControlRegisterPayloadOperandDeclaration,
)
from bedrock.isa.declaration.instruction.form.payload.cpuid_index import (
    InstructionFormCpuidIndexPayloadOperandDeclaration,
)
from bedrock.isa.declaration.instruction.form.payload.immediate import (
    InstructionFormImmediatePayloadOperandDeclaration,
)
from bedrock.isa.declaration.instruction.form.payload.relative_target import (
    InstructionFormRelativeTargetPayloadOperandDeclaration,
)

type _Fixed = Annotated[
    InstructionFormNextInstructionFixedOperandDeclaration
    | InstructionFormRegisterFixedOperandDeclaration
    | InstructionFormSizeFixedOperandDeclaration
    | InstructionFormValueFixedOperandDeclaration,
    Field(discriminator="kind"),
]

type _Payload = Annotated[
    InstructionFormControlRegisterPayloadOperandDeclaration
    | InstructionFormCpuidIndexPayloadOperandDeclaration
    | InstructionFormImmediatePayloadOperandDeclaration
    | InstructionFormRelativeTargetPayloadOperandDeclaration
    | InstructionFormFloatConstantPayloadOperandDeclaration,
    Field(discriminator="kind"),
]


class InstructionFormDeclaration(GenericInstructionFormDeclaration[_Fixed, _Payload]):
    """A form of FP, or of a module that builds on FP."""
