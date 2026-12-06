"""A field of an EA form's encoding."""

from collections.abc import Sequence
from typing import Literal

from bedrock.declaration.layout.field.letter import BitLayoutFieldLetter
from bedrock.declaration.main import Declaration
from bedrock.declaration.reference import SpecificationReferenceDeclaration


# A field is a layout field (D5) whose pattern is a variant's `encoding`, but its `allowed` holds names from `table`
# where a layout field holds integers, so it has a type of its own.
class EaFormFieldDeclaration(Declaration):
    """The bits `letter` marks select a register of `group`, or (`kind: size`) a size of `table`, one of `allowed` if
    it is written."""

    name: str
    letter: BitLayoutFieldLetter
    group: SpecificationReferenceDeclaration | None = None
    kind: Literal["size"] | None = None
    table: SpecificationReferenceDeclaration | None = None
    allowed: Sequence[str] = ()
