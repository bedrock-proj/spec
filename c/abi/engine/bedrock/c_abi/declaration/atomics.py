"""`atomics.yaml`: how the C atomic operations lower to instructions."""

from collections.abc import Sequence
from typing import Generic, Literal, TypeVar

from bedrock.declaration.directory import DirectoryDeclaration
from bedrock.declaration.latex_string import LatexString
from bedrock.declaration.list_collection import ListCollection
from bedrock.declaration.main import Declaration
from bedrock.declaration.reference import SpecificationReferenceDeclaration

PatternT = TypeVar("PatternT", covariant=True)


# `lowering` and `alternatives` have one shape and differ in the patterns they take.
class GenericAtomicLoweringDeclaration(Declaration, Generic[PatternT]):  # noqa: UP046
    """An instruction and the pattern it is used in. Without a pattern, the instruction alone does the operation."""

    instruction: SpecificationReferenceDeclaration
    pattern: PatternT | None = None


class AtomicPrimitiveDeclaration(Declaration):
    """An atomic operation, its lowering, and the lowerings a compiler may use in its place."""

    name: str
    description: LatexString
    lowering: GenericAtomicLoweringDeclaration[Literal["cas_loop", "ordered_access"]]
    alternatives: Sequence[GenericAtomicLoweringDeclaration[Literal["ordered_access"]]] = ()


class AtomicReadModifyWriteDeclaration(Declaration):
    """A fetch-and-modify operation and the one instruction that does it."""

    name: str
    description: LatexString
    instruction: SpecificationReferenceDeclaration


class AtomicsDeclaration(DirectoryDeclaration):
    """The atomic primitives and the read-modify-write operations."""

    FILE = "atomics.yaml"

    primitives: ListCollection[AtomicPrimitiveDeclaration]
    rmw: ListCollection[AtomicReadModifyWriteDeclaration]
