import pytest
from pydantic import ValidationError

from bedrock.declaration.format_string import FormatString
from bedrock.declaration.main import Declaration


class _Text(Declaration):
    text: FormatString


@pytest.mark.parametrize("text", ["ADD.{size} {src}, {dst}", "NOP", "e^{{x}}", ""])
def test_reads_a_template_of_names(text: str) -> None:
    value = _Text.model_validate({"text": text}).text
    assert isinstance(value, FormatString)
    assert value == text


@pytest.mark.parametrize("text", ["{}", "{0}", "{10}", "{src!r}", "{src:>4}", "{a.b}", "{a[0]}"])
def test_rejects_a_place_that_is_not_a_bare_name(text: str) -> None:
    with pytest.raises(ValidationError):
        _Text.model_validate({"text": text})


@pytest.mark.parametrize("text", ["open {", "close }"])
def test_rejects_an_unmatched_brace(text: str) -> None:
    with pytest.raises(ValidationError, match="not a format string"):
        _Text.model_validate({"text": text})


def test_places_are_the_names_in_order() -> None:
    syntax = _Text.model_validate({"text": "ADD.{size} {src}, {dst} {{literal}}"}).text
    assert syntax.places() == ["size", "src", "dst"]
