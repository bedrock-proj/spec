from __future__ import annotations

from bedrock.cpuid.field import CpuidFieldKind
from bedrock.cpuid.leaf import DirectoryLeaf
from bedrock.errors import LoadError


class ExtensionDirectoryLeaf(DirectoryLeaf):
    """Leaf 0 of the extension class. Each predicate of its indices is one extension's availability bit."""

    def discovery_leaves(self) -> dict[str, int]:
        """Each availability bit's path to the discovery leaf it gives: bit m of index n gives 64(n - 1) + m + 1
        (manual 16.6).
        """
        leaves: dict[str, int] = {}
        for index in self.indices:
            if not isinstance(index.index, int) or index.layout is None:
                raise LoadError(f"{index.path}: an extension directory index is one numbered result")
            for letter, field in index.fields.labelled():
                if field.kind is CpuidFieldKind.PREDICATE:
                    leaves[field.path] = 64 * (index.index - 1) + index.layout.run(letter).lsb + 1
        return leaves
