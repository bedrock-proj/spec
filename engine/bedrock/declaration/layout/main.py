"""A layout: `{pattern, fields}`, or a reference to a register format that has one."""

from collections.abc import Sequence
from typing import Annotated, Generic, Protocol, Self, TypeVar

from pydantic import Discriminator, Tag, model_validator

from bedrock.declaration.bit_string import BitString
from bedrock.declaration.layout.field.main import BitLayoutFieldDeclaration
from bedrock.declaration.list_collection import repeated_items
from bedrock.declaration.main import Declaration
from bedrock.declaration.reference import SpecificationReferenceDeclaration
from bedrock.declaration.tagged_reference import TaggedSpecificationReference


class BitLayoutField(Protocol):
    """What the frame reads of a field: the page table's linear address field (D22) shares none of the other layouts'
    field record beyond `name` and `letter`."""

    @property
    def name(self) -> str: ...

    @property
    def letter(self) -> str: ...


# The frame reads `letter` and `name`. Pydantic cannot build a schema from a Protocol bound alone, so the default gives
# the unparametrized frame a concrete field model.
FieldT = TypeVar("FieldT", bound=BitLayoutField, covariant=True, default=BitLayoutFieldDeclaration)


# An open frame must be covariant so that code taking a layout of one field type takes a layout of its subtype. PEP 695
# type parameters infer variance, and mypy infers pydantic fields as invariant, so the frame declares its TypeVar.
class GenericBitLayoutPatternDeclaration(Declaration, Generic[FieldT]):  # noqa: UP046
    """A bit pattern and the fields its letters mark, of the field type a layout chooses."""

    pattern: BitString
    fields: Sequence[FieldT]

    @model_validator(mode="after")
    def _check_letters_and_names(self) -> Self:
        letters = [field.letter for field in self.fields]
        repeated_letters = repeated_items(letters)
        if repeated_letters:
            raise ValueError(f"field letters written twice in a layout: {repeated_letters}")
        repeated_names = repeated_items(field.name for field in self.fields)
        if repeated_names:
            raise ValueError(f"field names written twice in a layout: {repeated_names}")
        marked = {char for char in self.pattern if char not in "01_"}
        if marked != set(letters):
            raise ValueError(
                f"pattern letters with no field: {sorted(marked - set(letters))}; "
                f"field letters not in the pattern: {sorted(set(letters) - marked)}"
            )
        return self


def _written(value: object) -> str:
    return (
        "reference"
        if isinstance(value, (TaggedSpecificationReference, SpecificationReferenceDeclaration))
        else "pattern"
    )


# YAML writes a reference with `!ref` and a pattern as a mapping.
type BitLayoutDeclaration[LayoutFieldT: BitLayoutField = BitLayoutFieldDeclaration] = Annotated[
    Annotated[GenericBitLayoutPatternDeclaration[LayoutFieldT], Tag("pattern")]
    | Annotated[SpecificationReferenceDeclaration, Tag("reference")],
    Discriminator(_written),
]
