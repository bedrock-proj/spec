"""An accuracy contract property: the result does not turn back as the source grows."""

from typing import Literal

from bedrock.declaration.latex_math_string import LatexMathString
from bedrock.declaration.main import Declaration


class AccuracyContractMonotonicPropertyDeclaration(Declaration):
    """The result is `nondecreasing` or `nonincreasing` in the source, over the interval `over` or the whole domain."""

    monotonic: Literal["nondecreasing", "nonincreasing"]
    over: LatexMathString | None = None
