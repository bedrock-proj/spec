"""`instruction.yaml` under `instructions/<mnemonic>/`: one instruction and its forms."""

from collections.abc import Mapping, Sequence
from typing import Annotated, Generic, Literal, Self, TypeVar, cast

from pydantic import Field, ValidationInfo, model_validator

from bedrock.declaration.latex_string import LatexString
from bedrock.declaration.list_collection import ListCollection
from bedrock.declaration.main import Declaration
from bedrock.declaration.reference import SpecificationReferenceDeclaration
from bedrock.isa.declaration.instruction.alias import InstructionAliasDeclaration
from bedrock.isa.declaration.instruction.flags.main import InstructionFlagsDeclaration
from bedrock.isa.declaration.instruction.form.fixed import GenericInstructionFormFixedOperandDeclaration
from bedrock.isa.declaration.instruction.form.main import GenericInstructionFormDeclaration, InstructionFormDeclaration
from bedrock.isa.declaration.instruction.form.payload import GenericInstructionFormPayloadOperandDeclaration
from bedrock.isa.declaration.instruction.implicit import InstructionImplicitDeclaration
from bedrock.isa.declaration.instruction.operand_name import InstructionOperandName
from bedrock.isa.declaration.instruction.operand_scope import InstructionOperandScope

FormT = TypeVar(
    "FormT",
    bound=GenericInstructionFormDeclaration[
        GenericInstructionFormFixedOperandDeclaration[object], GenericInstructionFormPayloadOperandDeclaration[object]
    ],
    covariant=True,
)


# A root that is not a mapping, or whose `operands` is not, has no operand names here; validating it reports the shape.
def _operand_names(data: object) -> frozenset[str]:
    operands = cast(dict[str, object], data).get("operands") if isinstance(data, dict) else None
    return frozenset(cast(dict[str, object], operands)) if isinstance(operands, dict) else frozenset()


# A module closes this frame with its form type, and adds the keys its instructions have (FP `fflags`).
class GenericInstructionDeclaration(Declaration, Generic[FormT]):  # noqa: UP046
    """An instruction: its operands, by name with their descriptions, and the forms that encode them.

    `repcc_observes` names the operand a `repcc` repeat tests, or is `computed`.
    """

    title: LatexString
    description: LatexString
    repeat: Literal["rep", "repcc"] | None = None
    # `computed` is a reserved word, never an operand name (D9); trying it first keeps it the word.
    repcc_observes: Annotated[
        Literal["computed"] | InstructionOperandName | None, Field(union_mode="left_to_right")
    ] = None
    privilege: Literal["supervisor"] | None = None
    required_cpuid: SpecificationReferenceDeclaration | None = None
    aliases: ListCollection[InstructionAliasDeclaration] = ()
    flags: InstructionFlagsDeclaration | None = None
    operands: Mapping[str, LatexString] = {}
    implicit: Mapping[str, InstructionImplicitDeclaration] = {}
    forms: Sequence[FormT]

    # Every place below that names an operand checks itself against this scope (ADR 0042).
    @model_validator(mode="before")
    @classmethod
    def _open_operand_scope(cls, data: object, info: ValidationInfo) -> object:
        InstructionOperandScope.open(info, _operand_names(data))
        return data

    @model_validator(mode="after")
    def _every_operand_used(self, info: ValidationInfo) -> Self:
        scope = InstructionOperandScope.of(info)
        unused = scope.names - scope.used if scope is not None else frozenset[str]()
        if unused:
            raise ValueError(f"operands no place names: {sorted(unused)}")
        return self


class InstructionDeclaration(GenericInstructionDeclaration[InstructionFormDeclaration]):
    """An instruction of a module that adds no instruction keys or words (the base module, CFI, WAIT)."""
