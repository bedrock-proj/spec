from __future__ import annotations

from pydantic import Field, PrivateAttr

from bedrock.cpuid.leaf import CpuidLeaf
from bedrock.entity import Entity

CLASS_BITS = 32
# Manual 16.6: every extension owns one discovery leaf in class 1; leaf 0 of class 1 is the extension directory.
EXTENSION_CLASS = 1
EXTENSION_DIRECTORY_LEAF = 0


class CpuidClass(Entity):
    """A discovery class. Its leaves are in classes/<class>/leaves/."""

    value: int = Field(ge=0, lt=1 << CLASS_BITS)
    description: str

    _leaves: list[CpuidLeaf] = PrivateAttr(default_factory=list)

    @property
    def leaves(self) -> tuple[CpuidLeaf, ...]:
        return tuple(self._leaves)
