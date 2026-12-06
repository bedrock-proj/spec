"""A layout: `{pattern, fields}`, or a reference to a register format that has one."""

from collections.abc import Sequence
from typing import Annotated, Generic, TypeVar

from pydantic import Discriminator, Tag

from bedrock.declaration.bit_string import BitString
from bedrock.declaration.main import Declaration
from bedrock.declaration.reference import SpecificationReferenceDeclaration

# No bound: the frame reads no key of its fields, and the page table's linear address field (D22) shares none of the
# other layouts' field record beyond `name` and `letter`.
FieldT = TypeVar("FieldT", covariant=True)


# An open frame must be covariant so that code taking a layout of one field type takes a layout of its subtype. PEP 695
# type parameters infer variance, and mypy infers pydantic fields as invariant, so the frame declares its TypeVar.
class GenericBitLayoutPatternDeclaration(Declaration, Generic[FieldT]):  # noqa: UP046
    """A bit pattern and the fields its letters mark, of the field type a layout chooses."""

    pattern: BitString
    fields: Sequence[FieldT]


def _written(value: object) -> str:
    return "reference" if isinstance(value, (str, SpecificationReferenceDeclaration)) else "pattern"


# YAML writes a reference as a string and a pattern as a mapping.
type BitLayoutDeclaration[LayoutFieldT] = Annotated[
    Annotated[GenericBitLayoutPatternDeclaration[LayoutFieldT], Tag("pattern")]
    | Annotated[SpecificationReferenceDeclaration, Tag("reference")],
    Discriminator(_written),
]
