"""The width of an operand: another operand's value, or a fixed size."""

from typing import Annotated

from pydantic import Field

from bedrock.declaration.reference import SpecificationReferenceDeclaration

# A name has no `/`, so it never reads as a reference; trying the reference first keeps `isa/size#Q` a reference.
type InstructionOperandWidthDeclaration = Annotated[
    SpecificationReferenceDeclaration | str, Field(union_mode="left_to_right")
]
"""A reference to a size, or the name of the operand (in the root `operands`) whose value is the size."""
