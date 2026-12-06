"""`atomics.yaml`: how the C atomic operations lower to instructions."""

from collections.abc import Sequence
from typing import Literal

from bedrock.declaration.latex_string import LatexString
from bedrock.declaration.main import Declaration
from bedrock.declaration.reference import SpecificationReferenceDeclaration


class AtomicLoweringDeclaration(Declaration):
    """An instruction and the pattern it is used in. Without a pattern, the instruction alone does the operation."""

    pattern: Literal["cas_loop", "ordered_access"] | None = None
    instruction: SpecificationReferenceDeclaration


class AtomicPrimitiveDeclaration(Declaration):
    """An atomic operation, its lowering, and the lowerings a compiler may use in its place."""

    name: str
    description: LatexString
    lowering: AtomicLoweringDeclaration
    alternatives: Sequence[AtomicLoweringDeclaration] = ()


class AtomicReadModifyWriteDeclaration(Declaration):
    """A fetch-and-modify operation and the one instruction that does it."""

    name: str
    description: LatexString
    instruction: SpecificationReferenceDeclaration


class AtomicsDeclaration(Declaration):
    """The atomic primitives and the read-modify-write operations."""

    primitives: Sequence[AtomicPrimitiveDeclaration]
    rmw: Sequence[AtomicReadModifyWriteDeclaration]
