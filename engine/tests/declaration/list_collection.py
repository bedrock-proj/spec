import pytest
from pydantic import ValidationError

from bedrock.declaration.list_collection import ListCollection, repeated_items
from bedrock.declaration.main import Declaration, validate


class _Item(Declaration):
    name: str


class _Items(Declaration):
    items: ListCollection[_Item]


def test_rejects_a_repeated_name() -> None:
    with pytest.raises(ValidationError, match=r"names written twice: \['a'\]"):
        validate(_Items, {"items": [{"name": "a"}, {"name": "b"}, {"name": "a"}]})


def test_names_every_repeated_name_sorted() -> None:
    with pytest.raises(ValidationError, match=r"names written twice: \['a', 'b'\]"):
        validate(_Items, {"items": [{"name": "b"}, {"name": "a"}, {"name": "b"}, {"name": "a"}]})


def test_keeps_the_order() -> None:
    assert [i.name for i in validate(_Items, {"items": [{"name": "b"}, {"name": "a"}]}).items] == ["b", "a"]


def test_repeated_items_are_each_named_once_and_sorted() -> None:
    assert repeated_items(["b", "a", "b", "c", "a", "b"]) == ["a", "b"]
    assert repeated_items(["a", "b"]) == []
