"""An EA form whose descriptor bytes follow it."""

from collections.abc import Sequence
from typing import Literal

from bedrock.declaration.latex_string import LatexString
from bedrock.declaration.main import Declaration
from bedrock.isa.declaration.ea.form.field.main import EaFormBitLayoutFieldDeclaration
from bedrock.isa.declaration.ea.form.variant import EaFormVariantDeclaration


class EaEscapeFormVariantDeclaration(EaFormVariantDeclaration):
    """An encoding and the number of descriptor bytes that follow it."""

    descriptor_bytes: int


class EaEscapeFormDeclaration(Declaration):
    """An escape to an extended descriptor."""

    title: LatexString
    kind: Literal["escape"]
    description: LatexString
    variants: Sequence[EaEscapeFormVariantDeclaration]
    fields: Sequence[EaFormBitLayoutFieldDeclaration] = ()
