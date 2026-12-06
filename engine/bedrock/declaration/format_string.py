"""Text with `{name}` places, written for Python's `str.format`."""

from string import Formatter
from typing import Self

from bedrock.declaration.string import DeclarationString


class FormatString(DeclarationString):
    """A `str.format` template whose every place is a bare name: no position, no conversion, no format spec.

    `{{` and `}}` stand for a literal brace.
    """

    __slots__ = ()

    @classmethod
    def _parse(cls, text: str) -> Self:
        template = cls(text)
        for name in template.places():
            if not name.isidentifier():
                raise ValueError(f"not a name place: {{{name}}}")
        return template

    def places(self) -> list[str]:
        """The names of the places, in order."""
        try:
            parsed = list(Formatter().parse(self))
        except ValueError as error:
            raise ValueError(f"not a format string: {error}") from error
        names: list[str] = []
        for _literal, name, spec, conversion in parsed:
            if name is None:
                continue
            if spec or conversion is not None:
                raise ValueError(f"a place has a conversion or a format spec: {self!r}")
            names.append(name)
        return names
