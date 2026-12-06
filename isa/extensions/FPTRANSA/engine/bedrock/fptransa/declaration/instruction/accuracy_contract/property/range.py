"""An accuracy contract property: the interval the result stays in."""

from bedrock.declaration.latex_math_string import LatexMathString
from bedrock.declaration.main import Declaration


class AccuracyContractRangePropertyDeclaration(Declaration):
    """Every result lies in the interval `range`."""

    range: LatexMathString
