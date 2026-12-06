import pytest
from pydantic import ValidationError

from bedrock.declaration.main import Declaration
from bedrock.fptransa.declaration.instruction.accuracy_contract.notation import (
    InstructionAccuracyContractNotationString,
)


class _Notation(Declaration):
    notation: InstructionAccuracyContractNotationString


@pytest.mark.parametrize("text", [r"e^{{x}}", r"\ln(1 + ({x}))", r"\log_{10}({x})"])
def test_reads_a_formula_with_the_argument(text: str) -> None:
    value = _Notation.model_validate({"notation": text}).notation
    assert isinstance(value, InstructionAccuracyContractNotationString)
    assert value == text


@pytest.mark.parametrize("text", [r"\sin(x)", "{x}$", r"\frac{{x}"])
def test_rejects_a_formula_without_the_argument_or_not_one_formula(text: str) -> None:
    with pytest.raises(ValidationError):
        _Notation.model_validate({"notation": text})
