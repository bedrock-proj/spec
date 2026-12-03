"""CPUID kinds. The base declares cpuid/classes/<class>/leaves/<leaf>/indices/, the extensions' availability bits
included. An extension declares only cpuid/indices/, the indices of its own discovery leaf, whose number comes from
its availability bit.
"""

from __future__ import annotations

from typing import Any, Literal

from bedrock.collection import Collection
from bedrock.collection.layout.directory import DirectoryLayout
from bedrock.cpuid.cpuid_class import CpuidClass
from bedrock.cpuid.cpuid_class.extension import ExtensionClass
from bedrock.cpuid.index import CpuidIndex
from bedrock.errors import LoadError
from bedrock.key.keys import Keys
from bedrock.key.name import Name
from bedrock.key.number import Number
from bedrock.key.scope import CollectionScope
from bedrock.loader.context import LoadContext
from bedrock.loader.kind import CollectionKind
from bedrock.unit import ExtensionUnit, Unit, extensions


class ClassKind(CollectionKind[Unit, CpuidClass]):
    def check(self, context: LoadContext, unit: Unit, classes: Collection[Any, CpuidClass]) -> None:
        if isinstance(unit, ExtensionUnit):
            raise LoadError(f"{unit.path}: an extension declares no CPUID classes or leaves")
        for item in classes:
            item.check_directory()
            if isinstance(item, ExtensionClass):
                item.check_availability(context)
        units = extensions(context.registry)
        if units and not any(item.holds_extensions for item in classes):
            raise LoadError(f"{units[0].path}: no CPUID extension class holds its discovery leaf")


class IndexKind(CollectionKind[Unit, CpuidIndex]):
    def check(self, context: LoadContext, unit: Unit, indices: Collection[Any, CpuidIndex]) -> None:
        if not isinstance(unit, ExtensionUnit):
            raise LoadError(f"{indices.path}: only an extension has the indices of its own discovery leaf")


CPUID_CLASSES = ClassKind(
    "cpuid/classes",
    DirectoryLayout("cpuid/classes", "class", "class"),
    Collection[Keys[Name[CollectionScope], Number[Literal[32], CollectionScope]], CpuidClass],
)
CPUID_INDICES = IndexKind(
    "cpuid/indices",
    DirectoryLayout("cpuid/indices", "index", "index"),
    Collection[Keys[Name[CollectionScope], Number[Literal[16], CollectionScope]], CpuidIndex],
)
