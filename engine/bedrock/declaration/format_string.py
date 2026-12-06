"""Text with `{name}` places, written for Python's `str.format`."""

from string import Formatter
from typing import Self

from pydantic import GetCoreSchemaHandler
from pydantic_core import CoreSchema, core_schema


class FormatString(str):
    """A `str.format` template whose every place is a bare name: no position, no conversion, no format spec.

    `{{` and `}}` stand for a literal brace.
    """

    __slots__ = ()

    @classmethod
    def __get_pydantic_core_schema__(cls, source: object, handler: GetCoreSchemaHandler) -> CoreSchema:
        return core_schema.no_info_after_validator_function(cls._parse, core_schema.str_schema())

    @classmethod
    def _parse(cls, text: str) -> Self:
        for name in _places(text):
            if not name.isidentifier():
                raise ValueError(f"not a name place: {{{name}}}")
        return cls(text)


def _places(text: str) -> list[str]:
    try:
        parsed = list(Formatter().parse(text))
    except ValueError as error:
        raise ValueError(f"not a format string: {error}") from error
    names: list[str] = []
    for _literal, name, spec, conversion in parsed:
        if name is None:
            continue
        if spec or conversion is not None:
            raise ValueError(f"a place has a conversion or a format spec: {text!r}")
        names.append(name)
    return names
