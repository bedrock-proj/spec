import pytest
from pydantic import ValidationError

from bedrock.declaration.latex_string import LatexString
from bedrock.declaration.main import Declaration


class _Text(Declaration):
    text: LatexString


@pytest.mark.parametrize("text", ["Plain words.", "The value is $S = 1$.", r"See \textbf{this}.", "", r"\(x\)"])
def test_reads_latex(text: str) -> None:
    value = _Text.model_validate({"text": text}).text
    assert isinstance(value, LatexString)
    assert value == text


@pytest.mark.parametrize("text", ["open {", "close }", "math $x", r"\begin{itemize} x", "$x}$"])
def test_rejects_unclosed_latex(text: str) -> None:
    with pytest.raises(ValidationError, match="not LaTeX"):
        _Text.model_validate({"text": text})


def test_rejects_a_number() -> None:
    with pytest.raises(ValidationError):
        _Text.model_validate({"text": 1})
