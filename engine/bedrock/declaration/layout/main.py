"""`{pattern, fields}`: a bit pattern and the fields its letters mark."""

from collections.abc import Sequence
from typing import Generic, TypeVar

from bedrock.declaration.bit_string import BitString
from bedrock.declaration.layout.field.described import DescribedBitLayoutFieldDeclaration
from bedrock.declaration.layout.field.main import BitLayoutFieldDeclaration
from bedrock.declaration.main import Declaration

FieldT = TypeVar("FieldT", bound=BitLayoutFieldDeclaration, covariant=True)


# An open frame must be covariant so that code taking GenericBitLayoutDeclaration[BitLayoutFieldDeclaration] takes
# every context's layout. PEP 695 type parameters infer variance, and mypy infers pydantic fields as invariant, so the
# frame declares its TypeVar.
class GenericBitLayoutDeclaration(Declaration, Generic[FieldT]):  # noqa: UP046
    """A layout whose field type a context chooses."""

    pattern: BitString
    fields: Sequence[FieldT] = ()


class BitLayoutDeclaration(GenericBitLayoutDeclaration[DescribedBitLayoutFieldDeclaration]):
    """A layout whose fields have only the keys of a described field."""
