"""CPUID classes. A class number decides its leaf space (manual 16.4), so each defined class is a type."""

from __future__ import annotations

from typing import Any, ClassVar, Literal

from pydantic import Field

from bedrock.collection import Collection
from bedrock.collection.layout.directory import DirectoryLayout
from bedrock.cpuid.leaf import CpuidLeaf, DirectoryLeaf, RootLeaf
from bedrock.entity import Entity
from bedrock.errors import LoadError
from bedrock.key.keys import Keys
from bedrock.key.name import Name
from bedrock.key.number import Number
from bedrock.key.scope import CollectionScope
from bedrock.loader.context import LoadContext


class CpuidClass(Entity):
    """value is the class number. directory_leaf is the type of its leaf 0."""

    children: ClassVar = {"leaves": DirectoryLayout("leaves", "leaf", "leaf")}
    directory_leaf: ClassVar[type[CpuidLeaf]]
    # The class that holds the extensions' discovery leaves.
    holds_extensions: ClassVar[bool] = False

    value: int
    description: str
    leaves: Collection[Keys[Name[CollectionScope], Number[Literal[16], CollectionScope]], CpuidLeaf] = Field(
        default_factory=lambda: Collection((), ())
    )

    @property
    def number(self) -> int:
        return self.value

    def check_directory(self) -> None:
        if not any(leaf.leaf == 0 for leaf in self.leaves):
            raise LoadError(f"{self.path}: leaf 0 is the class's {self.directory_leaf.__name__}")

    @classmethod
    def select(cls, data: Any, parent: Any, context: LoadContext, origin: str, relative: str) -> type[CpuidClass]:
        from bedrock.cpuid.cpuid_class.extension import ExtensionClass

        types: dict[int, type[CpuidClass]] = {0: BaseClass, 1: ExtensionClass, 2: ImplementationClass}
        value = data.get("value") if isinstance(data, dict) else None
        if value not in types:
            raise LoadError(f"{relative}: CPUID class {value} is not one the manual defines ({sorted(types)})")
        return types[value]


class BaseClass(CpuidClass):
    """Class 0: base identity. Its leaf 0 is the root leaf."""

    directory_leaf = RootLeaf


class ImplementationClass(CpuidClass):
    """Class 2: implementation properties."""

    directory_leaf = DirectoryLeaf
