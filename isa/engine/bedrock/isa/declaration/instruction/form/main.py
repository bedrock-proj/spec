"""One form of an instruction: an encoding and the operands it encodes, fixes and carries after it."""

from collections.abc import Mapping, Sequence
from typing import Generic, Self, TypeVar

from pydantic import model_validator

from bedrock.declaration.bit_string import BitString
from bedrock.declaration.main import Declaration
from bedrock.declaration.reference import SpecificationReferenceDeclaration
from bedrock.isa.declaration.instruction.form.field import InstructionFormFieldDeclaration
from bedrock.isa.declaration.instruction.form.fixed import (
    GenericInstructionFormFixedOperandDeclaration,
    InstructionFormFixedOperandDeclaration,
)
from bedrock.isa.declaration.instruction.form.operand_relation import InstructionFormOperandRelationDeclaration
from bedrock.isa.declaration.instruction.form.payload import (
    GenericInstructionFormPayloadOperandDeclaration,
    InstructionFormPayloadOperandDeclaration,
)
from bedrock.isa.declaration.instruction.form.syntax import InstructionFormSyntax
from bedrock.isa.declaration.instruction.implicit import InstructionImplicitDeclaration

FixedT = TypeVar("FixedT", bound=GenericInstructionFormFixedOperandDeclaration[object], covariant=True)
PayloadT = TypeVar("PayloadT", bound=GenericInstructionFormPayloadOperandDeclaration[object], covariant=True)


# A module that adds fixed or payload words or keys closes this frame with its own fixed and payload types.
class GenericInstructionFormDeclaration(Declaration, Generic[FixedT, PayloadT]):  # noqa: UP046
    """A form whose fixed and payload types a module chooses.

    A form not yet encoded (`tbd`) has no `encoding`; every other form has one (D6). `syntax` places the operands by
    their names in the instruction's root `operands`.
    """

    opcode_space: SpecificationReferenceDeclaration
    encoding: BitString | None = None
    tbd: bool = False
    fields: Sequence[InstructionFormFieldDeclaration] = ()
    fixed: Sequence[FixedT] = ()
    payload: Sequence[PayloadT] = ()
    implicit: Mapping[str, InstructionImplicitDeclaration] = {}
    overlaps: Sequence[InstructionFormOperandRelationDeclaration] = ()
    sums: Sequence[InstructionFormOperandRelationDeclaration] = ()
    syntax: InstructionFormSyntax
    required_cpuid: SpecificationReferenceDeclaration | None = None

    @model_validator(mode="after")
    def _encoded_unless_tbd(self) -> Self:
        if (self.encoding is None) != self.tbd:
            raise ValueError("a form has `encoding` exactly when it is not `tbd`")
        return self

    @model_validator(mode="after")
    def _operands_and_letters_match(self) -> Self:
        operands = [
            *(field.operand for field in self.fields),
            *(fixed.operand for fixed in self.fixed),
            *(payload.operand for payload in self.payload),
        ]
        twice = sorted({operand for operand in operands if operands.count(operand) > 1})
        if twice:
            raise ValueError(f"operands written twice in a form: {twice}")
        letters = [field.letter for field in self.fields]
        repeated = sorted({letter for letter in letters if letters.count(letter) > 1})
        if repeated:
            raise ValueError(f"field letters written twice in a form: {repeated}")
        if self.encoding is not None:
            marked = {bit for bit in self.encoding if bit not in "01_"}
            if marked - set(letters):
                raise ValueError(f"encoding letters with no field: {sorted(marked - set(letters))}")
            if set(letters) - marked:
                raise ValueError(f"field letters not in the encoding: {sorted(set(letters) - marked)}")
        return self


class InstructionFormDeclaration(
    GenericInstructionFormDeclaration[InstructionFormFixedOperandDeclaration, InstructionFormPayloadOperandDeclaration]
):
    """A form of the base module."""
