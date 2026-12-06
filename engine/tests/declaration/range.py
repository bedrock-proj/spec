import pytest
from pydantic import ValidationError

from bedrock.declaration.range import InclusiveRangeDeclaration


def test_integer_range_keeps_both_ends() -> None:
    assert InclusiveRangeDeclaration[int].model_validate({"start": 0, "end": 15}) == InclusiveRangeDeclaration[int](
        start=0, end=15
    )


def test_name_range_keeps_both_ends() -> None:
    assert InclusiveRangeDeclaration[str].model_validate({"start": "R0", "end": "R15"}).end == "R15"


def test_integer_range_rejects_a_name() -> None:
    with pytest.raises(ValidationError):
        InclusiveRangeDeclaration[int].model_validate({"start": "R0", "end": 15})


def test_range_rejects_an_unknown_key() -> None:
    with pytest.raises(ValidationError):
        InclusiveRangeDeclaration[int].model_validate({"start": 0, "end": 1, "step": 1})


def test_range_without_end_runs_to_the_domain_end() -> None:
    assert InclusiveRangeDeclaration[int].model_validate({"start": 4}).end is None


def test_range_rejects_a_missing_start() -> None:
    with pytest.raises(ValidationError):
        InclusiveRangeDeclaration[int].model_validate({"end": 4})
