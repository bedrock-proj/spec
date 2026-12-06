"""An EA form that addresses memory."""

from collections.abc import Sequence
from typing import Literal

from bedrock.declaration.latex_string import LatexString
from bedrock.declaration.main import Declaration
from bedrock.isa.declaration.ea.form.address.main import EaFormAddressDeclaration
from bedrock.isa.declaration.ea.form.field.main import EaFormBitLayoutFieldDeclaration
from bedrock.isa.declaration.ea.form.variant import EaFormVariantDeclaration


class EaMemoryFormDeclaration(Declaration):
    """A memory form and its address. An absolute form's address is its payload."""

    title: LatexString
    kind: Literal["memory"]
    role: Literal["absolute"] | None = None
    description: LatexString
    variants: Sequence[EaFormVariantDeclaration]
    fields: Sequence[EaFormBitLayoutFieldDeclaration] = ()
    address: EaFormAddressDeclaration
