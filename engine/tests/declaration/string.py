import pytest
from pydantic import BaseModel, ConfigDict, ValidationError

from bedrock.declaration.string import DeclarationString


class _Text(DeclarationString):
    __slots__ = ()


class _Holder(BaseModel):
    model_config = ConfigDict(strict=True)

    text: _Text


def test_keeps_the_text_as_the_subclass() -> None:
    text = _Holder.model_validate({"text": "a b"}).text
    assert (type(text), text) == (_Text, "a b")


def test_rejects_a_non_string() -> None:
    with pytest.raises(ValidationError):
        _Holder.model_validate({"text": 1})
