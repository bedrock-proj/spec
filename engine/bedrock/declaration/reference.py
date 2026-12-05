"""Cross-declaration path references (`Ref[T]`) and same-declaration local names (`LocalName[T]`)."""

from __future__ import annotations

from collections.abc import Callable
from types import UnionType
from typing import Any, Union, get_args, get_origin

from pydantic import GetCoreSchemaHandler
from pydantic_core import core_schema

from bedrock.declaration.error import LoadError
from bedrock.declaration.path import Path


def _unwrap_type(candidate: Any) -> type[Any] | None:
    metadata = getattr(candidate, "__pydantic_generic_metadata__", None)
    if isinstance(metadata, dict):
        meta_origin = metadata.get("origin")
        if isinstance(meta_origin, type):
            return meta_origin
    origin = get_origin(candidate)
    if origin is not None:
        return origin if isinstance(origin, type) else None
    return candidate if isinstance(candidate, type) else None


def _extract_expected_type(source_type: Any) -> type[Any] | tuple[type[Any], ...] | None:
    args = get_args(source_type)
    candidate = args[0] if args else None
    if candidate is None:
        return None
    origin = get_origin(candidate)
    if origin is Union or origin is UnionType:
        members: list[type[Any]] = []
        for member in get_args(candidate):
            resolved = _unwrap_type(member)
            if resolved is None:
                return None
            members.append(resolved)
        return tuple(members)
    return _unwrap_type(candidate)


def _check_expected_type(expected: type[Any] | tuple[type[Any], ...] | None, target: Any, subject: str) -> None:
    if expected is not None and not isinstance(target, expected):
        if isinstance(expected, tuple):
            names = " | ".join(cls.__name__ for cls in expected)
        else:
            names = expected.__name__
        raise LoadError(f"{subject} resolves to {type(target).__name__}, expected {names}")


def _reference_core_schema[R](
    validate_fn: Callable[[Any], R],
    serialize_fn: Callable[[R], str],
) -> core_schema.CoreSchema:
    return core_schema.no_info_plain_validator_function(
        validate_fn,
        serialization=core_schema.plain_serializer_function_ser_schema(serialize_fn),
    )


class Ref[T]:
    """Reference to another Entity addressed by declaration path."""

    def __init__(self, path: Path, expected_type: type[Any] | tuple[type[Any], ...] | None = None) -> None:
        self.path = path
        self._expected_type = expected_type
        self._target: T | None = None

    @property
    def resolved(self) -> bool:
        return self._target is not None

    @property
    def target(self) -> T:
        if self._target is None:
            raise LoadError(f"unresolved reference: {self.path}")
        return self._target

    def resolve(self, target: Any) -> None:
        """Bind target to this reference after checking optional expected type."""
        _check_expected_type(self._expected_type, target, str(self.path))
        self._target = target

    def __repr__(self) -> str:
        return f"Ref({self.path!s})"

    def __eq__(self, other: object) -> bool:
        return isinstance(other, Ref) and self.path == other.path

    def __hash__(self) -> int:
        return hash(self.path)

    @classmethod
    def __get_pydantic_core_schema__(
        cls,
        source_type: Any,
        _handler: GetCoreSchemaHandler,
    ) -> core_schema.CoreSchema:
        expected = _extract_expected_type(source_type)

        def _validate(value: Any) -> Ref[Any]:
            if isinstance(value, Ref):
                if value.resolved:
                    _check_expected_type(expected, value.target, str(value.path))
                    return value
                if expected is None or value._expected_type == expected:
                    return value
                return cls(value.path, expected_type=expected)
            try:
                parsed = Path.parse(value)
            except LoadError as error:
                raise ValueError(error.message) from None
            return cls(parsed, expected_type=expected)

        return _reference_core_schema(_validate, lambda ref: str(ref.path))


class LocalName[T]:
    """Reference by name to an item defined within the same declaration."""

    def __init__(self, name: str, expected_type: type[Any] | tuple[type[Any], ...] | None = None) -> None:
        if not name:
            raise LoadError("local name must not be empty")
        self.name = name
        self._expected_type = expected_type
        self._target: T | None = None

    @property
    def bound(self) -> bool:
        return self._target is not None

    @property
    def target(self) -> T:
        if self._target is None:
            raise LoadError(f"unbound local name: {self.name}")
        return self._target

    def bind(self, target: Any) -> None:
        """Bind a local member target by name after checking optional expected type."""
        _check_expected_type(self._expected_type, target, f"local name {self.name!r}")
        self._target = target

    def __repr__(self) -> str:
        return f"LocalName({self.name!r})"

    def __eq__(self, other: object) -> bool:
        return isinstance(other, LocalName) and self.name == other.name

    def __hash__(self) -> int:
        return hash(self.name)

    @classmethod
    def __get_pydantic_core_schema__(
        cls,
        source_type: Any,
        _handler: GetCoreSchemaHandler,
    ) -> core_schema.CoreSchema:
        expected = _extract_expected_type(source_type)

        def _validate(value: Any) -> LocalName[Any]:
            if isinstance(value, LocalName):
                if value.bound:
                    _check_expected_type(expected, value.target, f"local name {value.name!r}")
                    return value
                if expected is None or value._expected_type == expected:
                    return value
                return cls(value.name, expected_type=expected)
            if not isinstance(value, str) or not value:
                raise ValueError("local name must be a non-empty string")
            return cls(value, expected_type=expected)

        return _reference_core_schema(_validate, lambda item: item.name)
