"""A source value and the exact result an accuracy contract fixes for it."""

from collections.abc import Sequence

from bedrock.declaration.latex_math_string import LatexMathString
from bedrock.declaration.main import Declaration


class InstructionAccuracyContractAnchorDeclaration(Declaration):
    """For `source`, the instruction gives `result`; an instruction with more than one result gives a list, in the
    order of its notations."""

    source: LatexMathString
    result: LatexMathString | Sequence[LatexMathString]
