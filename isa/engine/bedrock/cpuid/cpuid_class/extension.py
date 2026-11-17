from __future__ import annotations

from typing import Any

from bedrock.collection.emits_keys import EmitsKeysMixin, EmittedKey
from bedrock.cpuid.cpuid_class import CpuidClass
from bedrock.cpuid.leaf.extension_directory import ExtensionDirectoryLeaf
from bedrock.errors import LoadError
from bedrock.key.number import Number
from bedrock.key.scope import CollectionScope
from bedrock.loader.context import LoadContext
from bedrock.unit import Unit


class ExtensionClass(CpuidClass, EmitsKeysMixin):
    """Class 1 (manual 16.6). Every extension owns the discovery leaf its availability bit gives; leaf 0 is the
    directory, whose predicates are the availability bits.
    """

    directory_leaf = ExtensionDirectoryLeaf
    holds_extensions = True

    def directory(self) -> ExtensionDirectoryLeaf:
        found = [leaf for leaf in self.leaves if isinstance(leaf, ExtensionDirectoryLeaf)]
        if len(found) != 1:
            raise LoadError(f"{self.path}: leaf 0 is the extension directory")
        return found[0]

    def emitted_keys(self, context: LoadContext, parent: Any, where: str) -> list[EmittedKey]:
        leaves = self.directory().discovery_leaves()
        keys = []
        for unit in units_with_availability(context):
            assert unit.availability is not None
            leaf = leaves.get(unit.availability.path)
            if leaf is None:
                raise LoadError(
                    f"{unit.path}: availability {unit.availability.path} is not a predicate of {self.directory().path}"
                )
            keys.append(EmittedKey(CollectionScope, self.path, Number(leaf, leaf), f"{unit.path} discovery leaf"))
        return keys

    def check_availability(self, context: LoadContext) -> None:
        """Every availability bit belongs to an extension."""
        taken = {unit.availability.path for unit in units_with_availability(context) if unit.availability is not None}
        for path in self.directory().discovery_leaves():
            if path not in taken:
                raise LoadError(f"{path}: no extension declares this availability bit")


def units_with_availability(context: LoadContext) -> list[Unit]:
    return [entity for entity in context.registry if isinstance(entity, Unit) and entity.availability is not None]
