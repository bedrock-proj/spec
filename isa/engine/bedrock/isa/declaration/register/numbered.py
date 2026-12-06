"""Numbered registers: one `register.yaml` that stands for registers numbered by a placeholder."""

from collections.abc import Mapping

from bedrock.declaration.latex_string import LatexString
from bedrock.declaration.layout.main import BitLayoutDeclaration
from bedrock.declaration.main import Declaration
from bedrock.declaration.range import InclusiveRangeDeclaration
from bedrock.declaration.reference import SpecificationReferenceDeclaration


class NumberedRegisterDeclaration(Declaration):
    """Registers numbered by a placeholder (`{n}` in `R{n}`). `array` gives the range of each placeholder, and the
    register numbered `i` has the operand encoding `encoding_base + i`."""

    description: LatexString
    array: Mapping[str, InclusiveRangeDeclaration[int]]
    encoding_base: int
    layout: BitLayoutDeclaration | SpecificationReferenceDeclaration | None = None
