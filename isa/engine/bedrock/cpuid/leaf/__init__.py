"""CPUID leaves. Which header index 0 holds depends on where the leaf is (manual 16.2, 16.4), so each place is a
type: the root leaf (class 0 leaf 0), the directory leaf of another class, and an information leaf (leaf 1 up).
"""

from __future__ import annotations

from typing import Any, ClassVar, Literal

from pydantic import Field

from bedrock.collection import Collection
from bedrock.collection.layout.directory import DirectoryLayout
from bedrock.cpuid.index import CpuidIndex
from bedrock.entity import Entity
from bedrock.key.keys import Keys
from bedrock.key.name import Name
from bedrock.key.number import Number
from bedrock.key.scope import CollectionScope
from bedrock.loader.context import LoadContext


class CpuidLeaf(Entity):
    """A leaf of a class. header names the fields of its index 0, which the engine defines."""

    children: ClassVar = {"indices": DirectoryLayout("indices", "index", "index", required=False)}
    header: ClassVar[tuple[str, ...]] = ()

    leaf: int
    description: str
    indices: Collection[Keys[Name[CollectionScope], Number[Literal[16], CollectionScope]], CpuidIndex] = Field(
        default_factory=lambda: Collection((), ())
    )

    @property
    def number(self) -> int:
        return self.leaf

    @classmethod
    def select(cls, data: Any, parent: Any, context: LoadContext, origin: str, relative: str) -> type[CpuidLeaf]:
        leaf = data.get("leaf") if isinstance(data, dict) else None
        return parent.directory_leaf if leaf == 0 else InformationLeaf


class RootLeaf(CpuidLeaf):
    header = ("MAX_CLASS", "MAX_LEAF", "MAX_INDEX")


class DirectoryLeaf(CpuidLeaf):
    header = ("MAX_LEAF", "MAX_INDEX")


class InformationLeaf(CpuidLeaf):
    header = ("MAX_INDEX",)
