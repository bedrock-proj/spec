"""The formula of a reference function, with a place for its argument."""

from typing import Self

from bedrock.declaration.latex_math_string import LatexMathString

_ARGUMENT = "{x}"


class InstructionAccuracyContractNotationString(LatexMathString):
    """LaTeX math without `$` in which the group `{x}` stands for the argument. `e^{{x}}` is `e` to the group that
    holds `{x}`."""

    __slots__ = ()

    @classmethod
    def _parse(cls, text: str) -> Self:
        notation = super()._parse(text)
        if _ARGUMENT not in notation:
            raise ValueError(f"no {_ARGUMENT} for the argument: {text!r}")
        return notation
