"""Normalized declaration paths (`collection/element#member`)."""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Any

from pydantic import GetCoreSchemaHandler
from pydantic_core import core_schema

from bedrock.declaration.error import LoadError

IDENTIFIER_RE = re.compile(r"^[A-Za-z0-9_]+$")


def is_identifier(value: str) -> bool:
    """Return True when value is a valid architectural/path identifier segment."""
    return IDENTIFIER_RE.fullmatch(value) is not None


@dataclass(frozen=True, order=True)
class Path:
    """Immutable declaration path of slash-separated segments plus optional `#fragment`."""

    segments: tuple[str, ...]
    fragment: str | None = None

    @classmethod
    def parse(cls, raw: str | Path) -> Path:
        """Parse and validate a declaration path string."""
        if isinstance(raw, Path):
            return raw
        if not isinstance(raw, str) or not raw:
            raise LoadError(f"invalid declaration path {raw!r}: path must be a non-empty string")
        if "#" in raw:
            base_part, fragment = raw.split("#", 1)
            if "#" in fragment or not fragment or "/" in fragment:
                raise LoadError(f"invalid declaration path fragment in {raw!r}")
            if any(not part for part in fragment.split(".")):
                raise LoadError(f"invalid dotted fragment in {raw!r}")
        else:
            base_part, fragment = raw, None

        if not base_part or base_part.startswith("/") or base_part.endswith("/"):
            raise LoadError(f"invalid declaration path {raw!r}")
        segments = tuple(base_part.split("/"))
        for segment in segments:
            if not segment or segment in {".", ".."}:
                raise LoadError(f"invalid segment {segment!r} in path {raw!r}")
        return cls(segments=segments, fragment=fragment)

    @property
    def parent(self) -> Path | None:
        if self.fragment is not None:
            if "." in self.fragment:
                return Path(segments=self.segments, fragment=self.fragment.rsplit(".", 1)[0])
            return Path(segments=self.segments, fragment=None)
        if len(self.segments) <= 1:
            return None
        return Path(segments=self.segments[:-1], fragment=None)

    @property
    def leaf(self) -> str:
        if self.fragment is not None:
            return self.fragment.rsplit(".", 1)[-1]
        return self.segments[-1]

    def child(self, segment: str) -> Path:
        """Return a sub-path by appending a collection or entity segment."""
        if self.fragment is not None:
            raise LoadError(f"cannot append segment {segment!r} below fragment path {self}")
        if not segment or "/" in segment or "#" in segment or segment in {".", ".."}:
            raise LoadError(f"invalid child path segment {segment!r}")
        return Path(segments=(*self.segments, segment), fragment=None)

    def member(self, name: str) -> Path:
        """Return an in-file member path (`#name` or `#outer.name`) under this declaration path."""
        if not name or "/" in name or "#" in name or "." in name:
            raise LoadError(f"invalid member fragment {name!r}")
        fragment = f"{self.fragment}.{name}" if self.fragment is not None else name
        return Path(segments=self.segments, fragment=fragment)

    def with_root(self, prefix: Path) -> Path:
        """Prepend prefix segments before this path."""
        return Path(segments=(*prefix.segments, *self.segments), fragment=self.fragment)

    def __str__(self) -> str:
        joined = "/".join(self.segments)
        return f"{joined}#{self.fragment}" if self.fragment is not None else joined

    @classmethod
    def __get_pydantic_core_schema__(
        cls,
        _source_type: Any,
        _handler: GetCoreSchemaHandler,
    ) -> core_schema.CoreSchema:
        def _validate(value: str | Path) -> Path:
            try:
                return cls.parse(value)
            except LoadError as error:
                raise ValueError(error.message) from None

        return core_schema.no_info_plain_validator_function(
            _validate,
            serialization=core_schema.plain_serializer_function_ser_schema(str),
        )
