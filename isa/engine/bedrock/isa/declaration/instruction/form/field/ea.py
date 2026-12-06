"""A field that selects an EA form."""

from collections.abc import Sequence
from typing import Literal

from bedrock.declaration.reference import SpecificationReferenceDeclaration
from bedrock.isa.declaration.instruction.form.field.main import InstructionFormFieldDeclaration
from bedrock.isa.declaration.instruction.operand_width import InstructionOperandWidthDeclaration


class InstructionFormEaFieldDeclaration(InstructionFormFieldDeclaration):
    """A form of the EA `profile` other than the `excluded` forms, used as `role`, of `width`."""

    kind: Literal["ea"]
    profile: SpecificationReferenceDeclaration
    role: Literal["address", "control_target", "value"]
    width: InstructionOperandWidthDeclaration
    excluded: Sequence[SpecificationReferenceDeclaration] = ()
