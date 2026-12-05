"""CPUID leaf declaration and non-overlapping index validation (`CpuidLeaf`, D5, D16)."""

from __future__ import annotations

from pydantic import Field as PydanticField

from bedrock.cpuid.header import CpuidHeader, HeaderField, selector
from bedrock.cpuid.index import CpuidIndex
from bedrock.declaration.collection import Collection
from bedrock.declaration.entity import Entity
from bedrock.declaration.error import LoadError
from bedrock.declaration.key.name import Name
from bedrock.declaration.path import Path


class CpuidLeaf(Entity):
    """Named 16-bit CPUID leaf owning an ordered collection of `CpuidIndex` results."""

    leaf: int = PydanticField(ge=0, le=0xFFFF)
    indices: Collection[Name, CpuidIndex] = PydanticField(
        default_factory=lambda: Collection(Path.parse("indices"), CpuidIndex)
    )

    @property
    def is_architectural_name(self) -> bool:
        return True

    def selector(self, class_value: int) -> int:
        """The selector of index 0 of this leaf in class `class_value`."""
        return selector(class_value, self.leaf)

    def header(self, class_value: int) -> tuple[HeaderField, ...]:
        return CpuidHeader.for_leaf(class_value, self.leaf)

    def check_indices(self, word_bits: int) -> None:
        """Check every index result against `word_bits` and reject overlapping index spans (D16)."""
        spans: list[tuple[int, int, CpuidIndex]] = []
        for idx in self.indices:
            idx.check_result(word_bits)
            span = idx.span
            spans.append((span.start, span.end, idx))
        spans.sort(key=lambda item: (item[0], item[1]))
        for prev, curr in zip(spans, spans[1:], strict=False):
            if curr[0] <= prev[1]:
                raise LoadError(
                    f"{self.path}: CPUID index ranges overlap: "
                    f"{prev[2].name} ({prev[0]}..{prev[1]}) and {curr[2].name} ({curr[0]}..{curr[1]})"
                )
