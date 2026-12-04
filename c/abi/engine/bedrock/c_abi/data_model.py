"""The C data model (U-153): each C type's size in bits and its alignment in bytes, and the short type names that
helper signatures use.
"""

from __future__ import annotations

from typing import Annotated, Self

from pydantic import BaseModel, ConfigDict, Field, model_validator

from bedrock.bits import BYTE
from bedrock.entity import Entity
from bedrock.loader.kind import DeclarationKind


class TypeLayout(BaseModel):
    model_config = ConfigDict(extra="forbid")

    bits: int = Field(gt=0)
    align: int = Field(gt=0)

    @model_validator(mode="after")
    def _layout(self) -> Self:
        if self.bits % BYTE:
            raise ValueError(f"{self.bits} bits is not a whole number of bytes")
        if self.align & (self.align - 1):
            raise ValueError(f"alignment {self.align} is not a power of two")
        if (self.bits // BYTE) % self.align:
            raise ValueError(f"{self.bits // BYTE} bytes is not a multiple of the alignment {self.align}")
        return self


class DataModel(Entity):
    """Each C type by its name, in the order of the document's table, and each short type name of the helper
    signatures with the C type it stands for.
    """

    description: str
    types: dict[str, TypeLayout] = Field(min_length=1)
    abbreviations: dict[Annotated[str, Field(pattern=r"^\w+$")], str] = {}

    @model_validator(mode="after")
    def _abbreviations(self) -> Self:
        for short in self.abbreviations:
            if short in self.types:
                raise ValueError(f"abbreviation {short!r} is the name of a type")
        return self

    def signature_types(self) -> set[str]:
        """The type names a helper signature can use: the C types and their short names."""
        return set(self.types) | set(self.abbreviations)


DATA_MODEL = DeclarationKind("data_model", "data_model.yaml", DataModel)
