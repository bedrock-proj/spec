from __future__ import annotations

from typing import Any

from bedrock.collection.emits_keys import EmitsKeysMixin, EmittedKey
from bedrock.cpuid.cpuid_class import CpuidClass
from bedrock.cpuid.leaf.extension_directory import ExtensionDirectoryLeaf, extensions
from bedrock.key.number import Number
from bedrock.key.scope import CollectionScope
from bedrock.loader.context import LoadContext


class ExtensionClass(CpuidClass, EmitsKeysMixin):
    """Class 1 (manual 16.6). Every extension owns the discovery leaf its cpuid bit gives; leaf 0 is the directory."""

    directory_leaf = ExtensionDirectoryLeaf
    holds_extensions = True

    def emitted_keys(self, context: LoadContext, parent: Any, where: str) -> list[EmittedKey]:
        return [
            EmittedKey(
                CollectionScope, self.path, Number(unit.cpuid.leaf, unit.cpuid.leaf), f"{unit.path} discovery leaf"
            )
            for unit in extensions(context)
            if unit.cpuid is not None
        ]
