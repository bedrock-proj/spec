from typing import Literal

import pytest
from pydantic import ValidationError

from bedrock.isa.declaration.register.reset import RegisterResetDeclaration


def test_cold_value_is_an_integer_for_a_register() -> None:
    reset = RegisterResetDeclaration[int].model_validate({"cold": 0, "warm": "preserve"})
    assert reset.cold == 0


def test_cold_value_is_a_word_for_a_control_register() -> None:
    reset = RegisterResetDeclaration[Literal["platform"]].model_validate({"cold": "platform", "warm": "preserve"})
    assert reset.cold == "platform"


@pytest.mark.parametrize("data", [{"cold": 0, "warm": "clear"}, {"cold": "0", "warm": "preserve"}, {"cold": 0}])
def test_rejects(data: dict[str, object]) -> None:
    with pytest.raises(ValidationError):
        RegisterResetDeclaration[int].model_validate(data)
