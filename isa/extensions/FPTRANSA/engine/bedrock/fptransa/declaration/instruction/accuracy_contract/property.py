"""A property an accuracy contract guarantees for the approximate result."""

from typing import Literal

from bedrock.declaration.latex_math_string import LatexMathString
from bedrock.declaration.main import Declaration


class InstructionAccuracyContractPropertyDeclaration(Declaration):
    """The result is `symmetry` (`even` or `odd`) or `monotonic` (over the interval `over`), or lies in the interval
    `range`. Intervals are LaTeX math (D26)."""

    symmetry: Literal["even", "odd"] | None = None
    monotonic: Literal["nondecreasing", "nonincreasing"] | None = None
    over: LatexMathString | None = None
    range: LatexMathString | None = None
