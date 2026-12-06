"""`instruction.yaml` under `instructions/<mnemonic>/`: one instruction and its forms."""

from collections.abc import Mapping, Sequence
from typing import Annotated, Generic, Literal, TypeVar

from pydantic import Field

from bedrock.declaration.latex_string import LatexString
from bedrock.declaration.main import Declaration
from bedrock.declaration.reference import SpecificationReferenceDeclaration
from bedrock.isa.declaration.instruction.alias import InstructionAliasDeclaration
from bedrock.isa.declaration.instruction.flags.main import InstructionFlagsDeclaration
from bedrock.isa.declaration.instruction.form.fixed.main import InstructionFormFixedOperandDeclaration
from bedrock.isa.declaration.instruction.form.main import GenericInstructionFormDeclaration, InstructionFormDeclaration
from bedrock.isa.declaration.instruction.form.payload.main import InstructionFormPayloadOperandDeclaration
from bedrock.isa.declaration.instruction.implicit.main import InstructionImplicitDeclaration

FormT = TypeVar(
    "FormT",
    bound=GenericInstructionFormDeclaration[
        InstructionFormFixedOperandDeclaration, InstructionFormPayloadOperandDeclaration
    ],
    covariant=True,
)


# A module closes this frame with its form type, and adds the keys its instructions have (FP `fflags`).
class GenericInstructionDeclaration(Declaration, Generic[FormT]):  # noqa: UP046
    """An instruction: its operands, by name with their descriptions, and the forms that encode them.

    `repcc_observes` names the operand a `repcc` repeat tests, or is `computed`.
    """

    title: LatexString
    description: LatexString
    repeat: Literal["rep", "repcc"] | None = None
    # `computed` is a reserved word, never an operand name; trying it first keeps it the word.
    repcc_observes: Annotated[Literal["computed"] | str | None, Field(union_mode="left_to_right")] = None
    privilege: Literal["supervisor"] | None = None
    required_cpuid: SpecificationReferenceDeclaration | None = None
    aliases: Sequence[InstructionAliasDeclaration] = ()
    flags: InstructionFlagsDeclaration | None = None
    implicit: Mapping[str, InstructionImplicitDeclaration] = {}
    operands: Mapping[str, LatexString] = {}
    forms: Sequence[FormT]


class InstructionDeclaration(GenericInstructionDeclaration[InstructionFormDeclaration]):
    """An instruction of the base module, or of a module that adds no instruction keys."""
