"""A relocation place on an operand of an instruction."""

from collections.abc import Sequence
from typing import Literal

from bedrock.declaration.main import Declaration
from bedrock.declaration.reference import SpecificationReferenceDeclaration


class RelocationOperandPlaceDeclaration(Declaration):
    """An operand of this kind. With `instructions`, only in those instructions."""

    operand: Literal["immediate", "relative_target"]
    instructions: Sequence[SpecificationReferenceDeclaration] = ()
