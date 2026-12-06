"""An operand fixed to one operation size."""

from typing import Literal

from bedrock.declaration.reference import SpecificationReferenceDeclaration
from bedrock.isa.declaration.instruction.form.fixed.main import InstructionFormFixedOperandDeclaration


class InstructionFormSizeFixedOperandDeclaration(InstructionFormFixedOperandDeclaration):
    """The size `size`."""

    kind: Literal["size"]
    size: SpecificationReferenceDeclaration
