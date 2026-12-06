"""An accuracy contract property: the result is even or odd in the source."""

from typing import Literal

from bedrock.declaration.main import Declaration


class AccuracyContractSymmetryPropertyDeclaration(Declaration):
    """The result is an `even` or `odd` function of the source."""

    symmetry: Literal["even", "odd"]
