"""`size.yaml`: a module's sizes and the size tables that encode them."""

from collections.abc import Mapping
from typing import Generic, Self, TypeVar

from pydantic import model_validator

from bedrock.declaration.directory import DirectoryDeclaration
from bedrock.declaration.list_collection import ListCollection
from bedrock.isa.declaration.size.operand import GenericOperandSizeDeclaration, OperandSizeDeclaration
from bedrock.isa.declaration.size.set import SizeSetDeclaration

SizeT = TypeVar("SizeT", bound=GenericOperandSizeDeclaration[object], covariant=True)


class GenericSizeDeclaration(DirectoryDeclaration, Generic[SizeT]):  # noqa: UP046
    """The sizes, and each size table: the field value that encodes each size it names."""

    FILE = "size.yaml"

    sizes: ListCollection[SizeT]
    sets: Mapping[str, SizeSetDeclaration] = {}

    @model_validator(mode="after")
    def _set_keys_are_sizes(self) -> Self:
        names = {size.name for size in self.sizes}
        for table, size_set in self.sets.items():
            unknown = sorted(set(size_set.encodings) - names)
            if unknown:
                raise ValueError(f"size set {table!r} has keys that are not sizes: {unknown}")
        return self


class SizeDeclaration(GenericSizeDeclaration[OperandSizeDeclaration]):
    """The base module's sizes."""
