"""A field that holds a branch target relative to the instruction."""

from typing import Literal

from bedrock.isa.declaration.instruction.form.field.main import InstructionFormFieldDeclaration


class InstructionFormRelativeTargetFieldDeclaration(InstructionFormFieldDeclaration):
    """A target address as an offset from the instruction."""

    kind: Literal["relative_target"]
