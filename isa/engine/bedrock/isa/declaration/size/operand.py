"""A size: the number of bytes of an operand value, with its one-letter name and its name in words."""

from typing import Generic, TypeVar

from bedrock.declaration.latex_string import LatexString
from bedrock.declaration.main import Declaration

BytesT = TypeVar("BytesT", covariant=True)


# VECTOR gives a size's bytes as an implementation parameter, so a module chooses how `bytes` reads.
class GenericOperandSizeDeclaration(Declaration, Generic[BytesT]):  # noqa: UP046
    """A size whose `bytes` a module chooses."""

    name: str
    title: LatexString
    bytes: BytesT


class OperandSizeDeclaration(GenericOperandSizeDeclaration[int]):
    """A size of a fixed number of bytes."""
