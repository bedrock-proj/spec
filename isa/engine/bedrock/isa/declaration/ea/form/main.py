"""`form.yaml` under `ea/<profile>/`: one effective-address form."""

from collections.abc import Sequence
from typing import Generic, Literal, Self, TypeVar

from pydantic import model_validator

from bedrock.declaration.directory import DirectoryDeclaration
from bedrock.declaration.latex_string import LatexString
from bedrock.declaration.list_collection import repeated_items
from bedrock.isa.declaration.ea.form.address.main import EaFormAddressDeclaration
from bedrock.isa.declaration.ea.form.field import EaFormFieldDeclaration
from bedrock.isa.declaration.ea.form.variant import EaFormVariantDeclaration

KindT = TypeVar("KindT", covariant=True)

type EaFormKind = Literal["escape", "immediate", "memory"]
"""The `kind` words of the base module."""


# FP adds `float_immediate` by closing this frame with its words.
class GenericEaFormDeclaration(DirectoryDeclaration, Generic[KindT]):  # noqa: UP046
    """An EA form whose `kind` words a module chooses: an operand in memory at `address`, an immediate in the payload,
    or an escape. `role: absolute` marks the absolute memory form."""

    FILE = "form.yaml"

    title: LatexString
    description: LatexString
    kind: KindT
    role: Literal["absolute"] | None = None
    variants: Sequence[EaFormVariantDeclaration]
    fields: Sequence[EaFormFieldDeclaration] = ()
    address: EaFormAddressDeclaration | None = None

    @model_validator(mode="after")
    def _letters_match(self) -> Self:
        letters = [field.letter for field in self.fields]
        repeated = repeated_items(letters)
        if repeated:
            raise ValueError(f"field letters written twice in a form: {repeated}")
        for index, variant in enumerate(self.variants):
            marked = {bit for bit in variant.encoding if bit not in "01_"}
            if marked - set(letters):
                raise ValueError(f"variant {index} has encoding letters with no field: {sorted(marked - set(letters))}")
            if set(letters) - marked:
                raise ValueError(
                    f"variant {index} has field letters not in the encoding: {sorted(set(letters) - marked)}"
                )
        return self

    @model_validator(mode="after")
    def _address_fields_are_letters(self) -> Self:
        if self.address is not None:
            letters = {field.letter for field in self.fields}
            for name, term in (
                ("base", self.address.base),
                ("index", self.address.index),
                ("segment", self.address.segment),
            ):
                if term is not None and term.field is not None and term.field not in letters:
                    raise ValueError(f"address {name} field {term.field!r} is not a field letter of the form")
        return self


class EaFormDeclaration(GenericEaFormDeclaration[EaFormKind]):
    """An EA form of a module that adds no EA form words (the base module, VECTOR)."""
