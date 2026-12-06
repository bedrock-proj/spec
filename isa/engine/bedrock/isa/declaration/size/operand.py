"""A size: the number of bytes of an operand value, with its one-letter name and its name in words."""

from typing import Generic, TypeVar

from bedrock.declaration.latex_string import LatexString
from bedrock.declaration.main import Declaration

BytesT = TypeVar("BytesT", covariant=True)


# VECTOR adds the branch `{field, unit}` to `bytes` by closing this frame with its own type; FP adds `format` in its
# closed class.
class GenericOperandSizeDeclaration(Declaration, Generic[BytesT]):  # noqa: UP046
    """A size whose `bytes` a module chooses."""

    name: str
    title: LatexString
    bytes: BytesT


class OperandSizeDeclaration(GenericOperandSizeDeclaration[int]):
    """A size of a module that adds no size keys or branches (the base module)."""
