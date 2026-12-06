"""A place on an instruction where a relocation may apply."""

from collections.abc import Sequence
from typing import Literal

from bedrock.declaration.main import Declaration
from bedrock.declaration.reference import SpecificationReferenceDeclaration


class RelocationPlaceDeclaration(Declaration):
    """The payload of the EA form `form` names, an `operand` of this kind (only in `instructions`, if written), or the
    instruction `instruction` names."""

    form: SpecificationReferenceDeclaration | None = None
    operand: Literal["immediate", "relative_target"] | None = None
    instruction: SpecificationReferenceDeclaration | None = None
    instructions: Sequence[SpecificationReferenceDeclaration] = ()
