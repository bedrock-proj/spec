"""`size.yaml`: a module's sizes and the size tables that encode them."""

from collections.abc import Mapping, Sequence
from typing import Generic, TypeVar

from bedrock.declaration.main import Declaration
from bedrock.isa.declaration.size.operand import GenericOperandSizeDeclaration, OperandSizeDeclaration

SizeT = TypeVar("SizeT", bound=GenericOperandSizeDeclaration[object], covariant=True)


class GenericSizeDeclaration(Declaration, Generic[SizeT]):  # noqa: UP046
    """The sizes, and each size table: the field value that encodes each size it names."""

    sizes: Sequence[SizeT]
    sets: Mapping[str, Mapping[str, int]] = {}


class SizeDeclaration(GenericSizeDeclaration[OperandSizeDeclaration]):
    """The base module's sizes."""
