"""Extension discovery leaf calculation from CPUID directory availability bits (U-092, Q9)."""

from __future__ import annotations

from bedrock.cpuid.field.predicate import PredicateField
from bedrock.cpuid.leaf import CpuidLeaf
from bedrock.declaration.error import LoadError
from bedrock.declaration.path import Path


def discovery_leaves(directory_leaf: CpuidLeaf, word_bits: int) -> dict[Path, int]:
    """Compute extension discovery leaf number `word_bits * (index - 1) + lsb + 1` per availability predicate."""
    leaves: dict[Path, int] = {}
    for cpuid_index in directory_leaf.indices:
        if not isinstance(cpuid_index.index, int) or cpuid_index.layout is None:
            raise LoadError(
                f"{cpuid_index.path}: extension directory entries must use single integer index with layout"
            )
        for field in cpuid_index.layout.by_letter.values():
            if isinstance(field, PredicateField):
                leaves[field.path] = word_bits * (cpuid_index.index - 1) + field.bits.lsb + 1
    return leaves
