"""`instruction.yaml` under `instructions/<mnemonic>/`: one instruction and its forms."""

from collections.abc import Mapping, Sequence
from typing import Annotated, Generic, Literal, Self, TypeVar, cast

from pydantic import Discriminator, Tag, ValidationInfo, model_validator

from bedrock.declaration.directory import DirectoryDeclaration
from bedrock.declaration.latex_string import LatexString
from bedrock.declaration.list_collection import ListCollection
from bedrock.declaration.reference import SpecificationReferenceDeclaration
from bedrock.isa.declaration.instruction.alias import InstructionAliasDeclaration
from bedrock.isa.declaration.instruction.flags.main import InstructionFlagsDeclaration
from bedrock.isa.declaration.instruction.form.fixed import GenericInstructionFormFixedOperandDeclaration
from bedrock.isa.declaration.instruction.form.main import GenericInstructionFormDeclaration, InstructionFormDeclaration
from bedrock.isa.declaration.instruction.form.payload import GenericInstructionFormPayloadOperandDeclaration
from bedrock.isa.declaration.instruction.implicit import InstructionImplicitDeclaration
from bedrock.isa.declaration.instruction.operand_key import InstructionOperandKey
from bedrock.isa.declaration.instruction.operand_name import InstructionOperandName
from bedrock.isa.declaration.instruction.operand_scope import InstructionOperandScope

FormT = TypeVar(
    "FormT",
    bound=GenericInstructionFormDeclaration[
        GenericInstructionFormFixedOperandDeclaration[object], GenericInstructionFormPayloadOperandDeclaration[object]
    ],
    covariant=True,
)


# A root without `operands`, or that is not a mapping, has no operands. A root whose `operands` is not a mapping has no
# scope: validating `operands` reports the shape alone, and the names go unchecked.
def _operand_names(data: object) -> frozenset[str] | None:
    operands: object = cast(dict[str, object], data).get("operands", {}) if isinstance(data, dict) else {}
    return frozenset(cast(dict[str, object], operands)) if isinstance(operands, dict) else None


def _observed(value: object) -> str:
    return "word" if value == "computed" else "name"


# A module closes this frame with its form type, and adds the keys its instructions have (FP `fflags`).
class GenericInstructionDeclaration(DirectoryDeclaration, Generic[FormT]):  # noqa: UP046
    """An instruction: its operands, by name with their descriptions, and the forms that encode them.

    `repcc_observes` names the operand a `repcc` repeat tests, or is `computed`.
    """

    FILE = "instruction.yaml"

    title: LatexString
    description: LatexString
    repeat: Literal["rep", "repcc"] | None = None
    # `computed` is a reserved word, never an operand name (D9).
    repcc_observes: (
        Annotated[
            Annotated[Literal["computed"], Tag("word")] | Annotated[InstructionOperandName, Tag("name")],
            Discriminator(_observed),
        ]
        | None
    ) = None
    privilege: Literal["supervisor"] | None = None
    required_cpuid: SpecificationReferenceDeclaration | None = None
    aliases: ListCollection[InstructionAliasDeclaration] = ()
    flags: InstructionFlagsDeclaration | None = None
    operands: Mapping[InstructionOperandKey, LatexString] = {}
    implicit: Mapping[str, InstructionImplicitDeclaration] = {}
    forms: Sequence[FormT]

    # Every place below that names an operand checks itself against this scope (ADR 0042).
    @model_validator(mode="before")
    @classmethod
    def _open_operand_scope(cls, data: object, info: ValidationInfo) -> object:
        names = _operand_names(data)
        if names is None:
            InstructionOperandScope.close(info)
        else:
            InstructionOperandScope.open(info, names)
        return data

    @model_validator(mode="after")
    def _every_operand_used(self, info: ValidationInfo) -> Self:
        scope = InstructionOperandScope.of(info)
        unused = scope.names - scope.used if scope is not None else frozenset[str]()
        if unused:
            raise ValueError(f"operands that no place names: {sorted(unused)}")
        return self

    @model_validator(mode="after")
    def _aliases_set_table_fields(self) -> Self:
        for alias in self.aliases:
            for index, form in enumerate(self.forms):
                if not any(field.operand == alias.operand and field.kind == "table" for field in form.fields):
                    raise ValueError(
                        f"alias {alias.name!r} sets {alias.operand!r}, which is not a table field in form {index}"
                    )
        return self


class InstructionDeclaration(GenericInstructionDeclaration[InstructionFormDeclaration]):
    """An instruction of a module that adds no instruction keys or words (the base module, CFI, WAIT)."""
