import pytest
from pydantic import BaseModel, ValidationError

from bedrock.declaration.content import CONTENT_CONFIG, Items, iter_parts, walk_content


class Pair(BaseModel):
    model_config = CONTENT_CONFIG

    first: int
    rest: list[int]


def test_parts_of_a_model_are_its_field_values() -> None:
    assert list(iter_parts(Pair(first=1, rest=[2, 3]))) == [1, [2, 3]]


def test_parts_of_a_sequence_are_its_elements_and_a_scalar_has_none() -> None:
    assert list(iter_parts((1, 2))) == [1, 2]
    assert list(iter_parts([1])) == [1]
    assert list(iter_parts("text")) == []


def test_walk_yields_a_value_before_its_parts() -> None:
    assert list(walk_content(Pair(first=1, rest=[2, 3]))) == [Pair(first=1, rest=[2, 3]), 1, [2, 3], 2, 3]


def test_parts_of_a_mapping_are_its_values_and_of_a_set_its_elements() -> None:
    assert list(iter_parts({"a": 1, "b": 2})) == [1, 2]
    assert set(iter_parts({3, 4})) == {3, 4}
    assert list(iter_parts(frozenset({5}))) == [5]


class Numbers(BaseModel):
    model_config = CONTENT_CONFIG

    numbers: Items[int]


def test_items_read_a_list_as_a_tuple() -> None:
    assert Numbers.model_validate({"numbers": [1, 2]}).numbers == (1, 2)


def test_items_still_validate_each_element_strictly() -> None:
    with pytest.raises(ValidationError):
        Numbers.model_validate({"numbers": ["1"]})
