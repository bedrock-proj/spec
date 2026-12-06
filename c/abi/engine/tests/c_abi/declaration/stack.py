import pytest
from pydantic import ValidationError

from bedrock.c_abi.declaration.stack import CallStackDeclaration
from bedrock.declaration.main import load
from tests.specification import C_ABI


def test_stack_reads() -> None:
    stack = load(CallStackDeclaration, C_ABI / "stack.yaml")
    assert (stack.alignment, stack.argument_slot, stack.first_argument, stack.red_zone) == (16, 16, 16, 0)


def test_rejects_a_string_number() -> None:
    with pytest.raises(ValidationError):
        CallStackDeclaration.model_validate(
            {"alignment": "16", "argument_slot": 16, "first_argument": 16, "red_zone": 0}
        )
