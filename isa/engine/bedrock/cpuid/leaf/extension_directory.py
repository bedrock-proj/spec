from __future__ import annotations

from typing import Any

from bedrock.collection.emits_keys import EmitsKeysMixin, EmittedKey
from bedrock.cpuid.leaf import DirectoryLeaf
from bedrock.key.number import Number
from bedrock.key.scope import CollectionScope
from bedrock.loader.context import LoadContext
from bedrock.unit import Unit


class ExtensionDirectoryLeaf(DirectoryLeaf, EmitsKeysMixin):
    """Leaf 0 of the extension class. Its indices are generated from the extensions' cpuid bits."""

    def emitted_keys(self, context: LoadContext, parent: Any, where: str) -> list[EmittedKey]:
        numbers = sorted({unit.cpuid.index for unit in extensions(context) if unit.cpuid is not None})
        return [
            EmittedKey(CollectionScope, self.path, Number(number, number), "generated extension directory")
            for number in numbers
        ]


def extensions(context: LoadContext) -> list[Unit]:
    return [entity for entity in context.registry if isinstance(entity, Unit) and entity.cpuid is not None]
