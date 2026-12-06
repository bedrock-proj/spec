"""`form.yaml` under `ea/<profile>/`: one effective-address form."""

from collections.abc import Sequence
from typing import Generic, Literal, TypeVar

from bedrock.declaration.latex_string import LatexString
from bedrock.declaration.main import Declaration
from bedrock.isa.declaration.ea.form.address.main import EaFormAddressDeclaration
from bedrock.isa.declaration.ea.form.field import EaFormFieldDeclaration
from bedrock.isa.declaration.ea.form.variant import EaFormVariantDeclaration

KindT = TypeVar("KindT", covariant=True)

type EaFormKind = Literal["escape", "immediate", "memory"]
"""The `kind` words of the base module."""


# FP adds `float_immediate` by closing this frame with its words.
class GenericEaFormDeclaration(Declaration, Generic[KindT]):  # noqa: UP046
    """An EA form whose `kind` words a module chooses: an operand in memory at `address`, an immediate in the payload,
    or an escape. `role: absolute` marks the absolute memory form."""

    title: LatexString
    description: LatexString
    kind: KindT
    role: Literal["absolute"] | None = None
    variants: Sequence[EaFormVariantDeclaration]
    fields: Sequence[EaFormFieldDeclaration] = ()
    address: EaFormAddressDeclaration | None = None


class EaFormDeclaration(GenericEaFormDeclaration[EaFormKind]):
    """An EA form of a module that adds no EA form words (the base module, VECTOR)."""
