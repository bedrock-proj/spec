"""An EA form whose operand value is its payload."""

from collections.abc import Sequence
from typing import Generic, Literal, TypeVar

from bedrock.declaration.latex_string import LatexString
from bedrock.declaration.main import Declaration
from bedrock.isa.declaration.ea.form.field.main import EaFormBitLayoutFieldDeclaration
from bedrock.isa.declaration.ea.form.variant import EaFormVariantDeclaration

KindT = TypeVar("KindT", covariant=True)


# An extension adds its own immediate kind (FP `float_immediate`) by closing this frame.
class GenericEaImmediateFormDeclaration(Declaration, Generic[KindT]):  # noqa: UP046
    """An immediate form whose `kind` word a module chooses."""

    title: LatexString
    kind: KindT
    description: LatexString
    variants: Sequence[EaFormVariantDeclaration]
    fields: Sequence[EaFormBitLayoutFieldDeclaration] = ()


class EaImmediateFormDeclaration(GenericEaImmediateFormDeclaration[Literal["immediate"]]):
    """An integer immediate form."""
