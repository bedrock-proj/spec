"""One form of an instruction: an encoding and the operands it encodes, fixes and carries after it."""

from collections.abc import Mapping, Sequence
from typing import Annotated, Generic, Self, TypeVar

from pydantic import Field, model_validator

from bedrock.declaration.bit_string import BitString
from bedrock.declaration.format_string import FormatString
from bedrock.declaration.main import Declaration
from bedrock.declaration.reference import SpecificationReferenceDeclaration
from bedrock.isa.declaration.instruction.form.field.ea import InstructionFormEaFieldDeclaration
from bedrock.isa.declaration.instruction.form.field.immediate import InstructionFormImmediateFieldDeclaration
from bedrock.isa.declaration.instruction.form.field.register import InstructionFormRegisterFieldDeclaration
from bedrock.isa.declaration.instruction.form.field.register_pair import (
    InstructionFormRegisterPairFieldDeclaration,
)
from bedrock.isa.declaration.instruction.form.field.relative_target import (
    InstructionFormRelativeTargetFieldDeclaration,
)
from bedrock.isa.declaration.instruction.form.field.size import InstructionFormSizeFieldDeclaration
from bedrock.isa.declaration.instruction.form.field.table import InstructionFormTableFieldDeclaration
from bedrock.isa.declaration.instruction.form.fixed.main import InstructionFormFixedOperandDeclaration
from bedrock.isa.declaration.instruction.form.fixed.next_instruction import (
    InstructionFormNextInstructionFixedOperandDeclaration,
)
from bedrock.isa.declaration.instruction.form.fixed.register import InstructionFormRegisterFixedOperandDeclaration
from bedrock.isa.declaration.instruction.form.fixed.size import InstructionFormSizeFixedOperandDeclaration
from bedrock.isa.declaration.instruction.form.fixed.value import InstructionFormValueFixedOperandDeclaration
from bedrock.isa.declaration.instruction.form.overlap import InstructionFormOverlapDeclaration
from bedrock.isa.declaration.instruction.form.payload.control_register import (
    InstructionFormControlRegisterPayloadOperandDeclaration,
)
from bedrock.isa.declaration.instruction.form.payload.cpuid_index import (
    InstructionFormCpuidIndexPayloadOperandDeclaration,
)
from bedrock.isa.declaration.instruction.form.payload.immediate import (
    InstructionFormImmediatePayloadOperandDeclaration,
)
from bedrock.isa.declaration.instruction.form.payload.main import InstructionFormPayloadOperandDeclaration
from bedrock.isa.declaration.instruction.form.payload.relative_target import (
    InstructionFormRelativeTargetPayloadOperandDeclaration,
)
from bedrock.isa.declaration.instruction.form.sum import InstructionFormSumDeclaration
from bedrock.isa.declaration.instruction.implicit.main import InstructionImplicitDeclaration

type _Field = Annotated[
    InstructionFormEaFieldDeclaration
    | InstructionFormImmediateFieldDeclaration
    | InstructionFormRegisterFieldDeclaration
    | InstructionFormRegisterPairFieldDeclaration
    | InstructionFormRelativeTargetFieldDeclaration
    | InstructionFormSizeFieldDeclaration
    | InstructionFormTableFieldDeclaration,
    Field(discriminator="kind"),
]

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
    | InstructionFormRelativeTargetPayloadOperandDeclaration,
    Field(discriminator="kind"),
]

FixedT = TypeVar("FixedT", bound=InstructionFormFixedOperandDeclaration, covariant=True)
PayloadT = TypeVar("PayloadT", bound=InstructionFormPayloadOperandDeclaration, covariant=True)


# A module adds a fixed kind (VECTOR `address`) or a payload kind (FP `float_constant`) by closing this frame with the
# base kinds and its own.
class GenericInstructionFormDeclaration(Declaration, Generic[FixedT, PayloadT]):  # noqa: UP046
    """A form whose fixed and payload kinds a module chooses.

    A form not yet encoded (`tbd`) has no `encoding`; every other form has one. `syntax` places the operands by their
    names in the instruction's root `operands`.
    """

    opcode_space: SpecificationReferenceDeclaration
    encoding: BitString | None = None
    tbd: bool = False
    fields: Sequence[_Field] = ()
    fixed: Sequence[FixedT] = ()
    payload: Sequence[PayloadT] = ()
    implicit: Mapping[str, InstructionImplicitDeclaration] = {}
    overlaps: Sequence[InstructionFormOverlapDeclaration] = ()
    sums: Sequence[InstructionFormSumDeclaration] = ()
    required_cpuid: SpecificationReferenceDeclaration | None = None
    syntax: FormatString

    @model_validator(mode="after")
    def _encoded_unless_tbd(self) -> Self:
        if (self.encoding is None) != self.tbd:
            raise ValueError("a form has `encoding` exactly when it is not `tbd`")
        return self


class InstructionFormDeclaration(GenericInstructionFormDeclaration[_Fixed, _Payload]):
    """A form of the base module."""
