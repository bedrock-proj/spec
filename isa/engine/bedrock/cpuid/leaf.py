from __future__ import annotations

from pydantic import Field, PrivateAttr

from bedrock.cpuid.index import CpuidIndex
from bedrock.entity import Entity

LEAF_BITS = 16


class CpuidLeaf(Entity):
    """An information leaf of a class. Its indices are in leaves/<leaf>/indices/."""

    leaf: int = Field(ge=0, lt=1 << LEAF_BITS)
    description: str

    _indices: list[CpuidIndex] = PrivateAttr(default_factory=list)

    @property
    def indices(self) -> tuple[CpuidIndex, ...]:
        return tuple(self._indices)
