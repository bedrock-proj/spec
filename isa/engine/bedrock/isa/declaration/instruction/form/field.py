"""A field of an instruction form's encoding."""

from collections.abc import Sequence
from typing import Annotated, Literal

from pydantic import Discriminator, Field, Tag

from bedrock.declaration.layout.field.letter import BitLayoutFieldLetter
from bedrock.declaration.main import Declaration
from bedrock.declaration.reference import SpecificationReferenceDeclaration
from bedrock.declaration.set import ScalarSetDeclaration
from bedrock.isa.declaration.instruction.operand_name import InstructionOperandName


def _written(value: object) -> str:
    written_reference = isinstance(value, str) and "/" in value
    return "reference" if written_reference or isinstance(value, SpecificationReferenceDeclaration) else "name"


# A field is a layout field (D5) whose pattern is the form's `encoding`, but it names an operand where a layout field
# has a `name`, and its `value` and `allowed` hold other things, so it has a type of its own.
class InstructionFormFieldDeclaration(Declaration):
    """The bits `letter` marks in the encoding encode `operand`, a name in the instruction's root `operands`.

    `group`, `profile` and `table` name what the field selects from; `width` is a size or the operand that holds one.
    `allowed` restricts the values: integers for an immediate, names from `table` for a size or a table field.
    `excluded` leaves out registers, or names from `table`.
    """

    operand: InstructionOperandName
    letter: BitLayoutFieldLetter
    kind: Literal["ea", "immediate", "register", "register_pair", "relative_target", "size", "table"]
    group: SpecificationReferenceDeclaration | None = None
    profile: SpecificationReferenceDeclaration | None = None
    table: SpecificationReferenceDeclaration | None = None
    # A reference has a `/` and an operand name has none.
    width: (
        Annotated[
            Annotated[SpecificationReferenceDeclaration, Tag("reference")]
            | Annotated[InstructionOperandName, Tag("name")],
            Discriminator(_written),
        ]
        | None
    ) = None
    signed: bool = False
    role: Literal["address", "control_target", "value"] | None = None
    value: Literal["bitmap", "enumeration"] | None = None
    allowed: Annotated[
        ScalarSetDeclaration[int] | ScalarSetDeclaration[str] | None, Field(union_mode="left_to_right")
    ] = None
    excluded: Annotated[
        Sequence[SpecificationReferenceDeclaration] | Sequence[str], Field(union_mode="left_to_right")
    ] = ()
