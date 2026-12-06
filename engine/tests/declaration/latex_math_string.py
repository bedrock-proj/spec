import pytest
from pydantic import ValidationError

from bedrock.declaration.latex_math_string import LatexMathString
from bedrock.declaration.main import Declaration


class _Formula(Declaration):
    formula: LatexMathString


@pytest.mark.parametrize("text", ["+0", r"+\infty", r"[0, +\infty)", r"\sqrt{2}", "e^{x} - 1", r"\log_{10}(x)"])
def test_reads_one_formula(text: str) -> None:
    value = _Formula.model_validate({"formula": text}).formula
    assert isinstance(value, LatexMathString)
    assert value == text


@pytest.mark.parametrize("text", ["open {", "a$ $b", "$x$", ""])
def test_rejects_what_is_not_one_formula(text: str) -> None:
    with pytest.raises(ValidationError):
        _Formula.model_validate({"formula": text})
