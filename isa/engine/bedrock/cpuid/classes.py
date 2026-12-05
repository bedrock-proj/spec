"""CPUID class declaration owning leaves (`CpuidClass`, D5)."""

from __future__ import annotations

from pydantic import Field as PydanticField

from bedrock.cpuid.leaf import CpuidLeaf
from bedrock.declaration.collection import Collection
from bedrock.declaration.entity import Entity
from bedrock.declaration.error import LoadError
from bedrock.declaration.key.name import Name
from bedrock.declaration.path import Path


class CpuidClass(Entity):
    """CPUID information class owning an ordered collection of `CpuidLeaf`s."""

    value: int = PydanticField(ge=0, le=0xFFFF_FFFF)
    leaves: Collection[Name, CpuidLeaf] = PydanticField(
        default_factory=lambda: Collection(Path.parse("leaves"), CpuidLeaf)
    )

    @property
    def is_architectural_name(self) -> bool:
        return True

    def leaf_by_number(self, number: int) -> CpuidLeaf | None:
        return next((leaf for leaf in self.leaves if leaf.leaf == number), None)

    def check_leaves(self, word_bits: int) -> None:
        """Verify unique leaf numbers, mandatory leaf 0 directory, and all leaf indices."""
        seen: dict[int, CpuidLeaf] = {}
        for leaf in self.leaves:
            if leaf.leaf in seen:
                raise LoadError(f"{self.path}: duplicate CPUID leaf number {leaf.leaf:#06x}")
            seen[leaf.leaf] = leaf
            leaf.check_indices(word_bits)
        if 0 not in seen:
            raise LoadError(f"{self.path}: CPUID class must declare leaf 0 directory")
