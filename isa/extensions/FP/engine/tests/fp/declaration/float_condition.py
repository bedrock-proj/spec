import pytest
from pydantic import ValidationError

from bedrock.declaration.main import load
from bedrock.fp.declaration.float_condition import FloatConditionDeclaration
from tests.specification import ISA

FP = ISA / "extensions/FP"


def test_float_conditions_read() -> None:
    conditions = load(FloatConditionDeclaration, FP / "float_condition.yaml").conditions
    assert len(conditions) == 16
    assert conditions[0].name == "F"


def test_rejects_an_alias() -> None:
    with pytest.raises(ValidationError):
        FloatConditionDeclaration.model_validate(
            {"conditions": [{"name": "F", "value": 0, "description": "d", "aliases": ["N"]}]}
        )
