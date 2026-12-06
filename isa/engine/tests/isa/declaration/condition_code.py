import pytest
from pydantic import ValidationError

from bedrock.declaration.main import load
from bedrock.isa.declaration.condition_code import ConditionCodeDeclaration, ConditionCodeNamedValueDeclaration
from tests.specification import ISA


def test_condition_codes_read() -> None:
    conditions = load(ConditionCodeDeclaration, ISA / "condition_code.yaml").conditions
    assert len(conditions) == 16
    assert [condition.value for condition in conditions] == list(range(16))


def test_aliases_are_optional() -> None:
    conditions = {
        condition.name: condition
        for condition in load(ConditionCodeDeclaration, ISA / "condition_code.yaml").conditions
    }
    assert conditions["T"].aliases == ()
    assert conditions["EQ"].aliases == ["Z"]


def test_rejects_an_alias_that_is_not_a_list() -> None:
    with pytest.raises(ValidationError):
        ConditionCodeNamedValueDeclaration.model_validate(
            {"name": "EQ", "value": 2, "description": "d", "aliases": "Z"}
        )
