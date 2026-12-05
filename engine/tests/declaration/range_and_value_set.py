"""Unit tests for Range and ValueSet."""

from __future__ import annotations

import pytest
from pydantic import BaseModel, ValidationError

from bedrock.declaration.error import LoadError
from bedrock.declaration.range import Range, expand_range
from bedrock.declaration.value_set import ValueSet, constrain_values


class _Holder(BaseModel):
    allowed: ValueSet


def test_range_expansion_and_validation() -> None:
    assert list(expand_range(2, 4)) == [2, 3, 4]
    assert list(Range(start=0, end=2).expand()) == [0, 1, 2]
    with pytest.raises(ValueError, match="exceeds"):
        expand_range(5, 4)


def test_value_set_from_list_or_range() -> None:
    from_list = _Holder.model_validate({"allowed": ["byte", 4]})
    assert from_list.allowed.values() == ("byte", 4)
    assert from_list.allowed.contains("byte")
    assert from_list.allowed.contains(4)
    assert not from_list.allowed.contains(True)

    from_range = _Holder.model_validate({"allowed": {"start": 1, "end": 3}})
    assert from_range.allowed.values() == (1, 2, 3)

    multi_range = _Holder.model_validate({"allowed": [{"start": 0x2, "end": 0x3}, {"start": 0xA, "end": 0xB}]})
    assert multi_range.allowed.values() == (2, 3, 10, 11)

    table = {"EQ": 2, "NE": 3, "LT": 4}
    assert constrain_values(table, 4, allowed=ValueSet(["EQ", "LT"]), excluded=None, what="op") == frozenset({2, 4})
    assert constrain_values(table, 4, allowed=None, excluded=ValueSet(["NE"]), what="op") == frozenset({2, 4})
    assert constrain_values(None, 2, allowed=None, excluded=ValueSet([0]), what="imm") == frozenset({1, 2, 3})

    with pytest.raises(LoadError, match="not in its value table"):
        constrain_values(table, 4, allowed=ValueSet(["BOGUS"]), excluded=None, what="op")
    with pytest.raises(ValidationError):
        _Holder.model_validate({"allowed": []})
    with pytest.raises(ValidationError):
        _Holder.model_validate({"allowed": [1, 1]})
