"""The C data model (U-153): each C type's size in bits and its alignment in bytes."""

from __future__ import annotations

from typing import Self

from pydantic import BaseModel, ConfigDict, Field, model_validator

from bedrock.entity import Entity
from bedrock.loader.kind import DeclarationKind

BYTE = 8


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
    """Each C type by its name, in the order of the document's table."""

    description: str
    types: dict[str, TypeLayout] = Field(min_length=1)


DATA_MODEL = DeclarationKind("data_model", "data_model.yaml", DataModel)
