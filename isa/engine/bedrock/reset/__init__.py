"""Reset value hierarchy, Reset pair, and ResetMixin for architectural state (D5)."""

from __future__ import annotations

from abc import ABC
from typing import Annotated, Self

from pydantic import BaseModel, ConfigDict, Field, PlainValidator


class ResetValue(BaseModel, ABC):
    """Abstract base for one warm or cold reset rule."""

    model_config = ConfigDict(extra="forbid")

    def __new__(cls, *args: object, **kwargs: object) -> Self:
        if cls is ResetValue:
            raise TypeError("ResetValue is abstract and must be subclassed")
        return super().__new__(cls)


from bedrock.reset.copied import CopiedReset  # noqa: E402
from bedrock.reset.implementation import ImplementationReset  # noqa: E402
from bedrock.reset.integer import IntegerReset  # noqa: E402
from bedrock.reset.platform import PlatformReset  # noqa: E402
from bedrock.reset.preserved import PreservedReset  # noqa: E402

_RESET_KEYWORDS: dict[str, type[ResetValue]] = {
    "preserve": PreservedReset,
    "platform": PlatformReset,
    "implementation": ImplementationReset,
}


def parse_reset_value(raw: object) -> ResetValue:
    """Validate raw YAML reset entry into a typed `ResetValue` instance."""
    if isinstance(raw, ResetValue):
        return raw
    if isinstance(raw, bool):
        raise ValueError(f"reset value cannot be bool ({raw!r})")
    if isinstance(raw, int):
        return IntegerReset(value=raw)
    if isinstance(raw, str) and raw in _RESET_KEYWORDS:
        return _RESET_KEYWORDS[raw]()
    if isinstance(raw, dict) and set(raw.keys()) == {"from"}:
        return CopiedReset.model_validate(raw)
    raise ValueError(f"invalid reset value {raw!r}")


ResetValueField = Annotated[ResetValue, PlainValidator(parse_reset_value)]


class Reset(BaseModel):
    """Warm and cold reset behavior; omitted entries default to zero."""

    model_config = ConfigDict(extra="forbid")

    warm: ResetValueField = Field(default_factory=lambda: IntegerReset(value=0))
    cold: ResetValueField = Field(default_factory=lambda: IntegerReset(value=0))


class ResetMixin(BaseModel):
    """Mixin for architectural state declarations carrying warm/cold reset rules."""

    reset: Reset = Field(default_factory=Reset)


CopiedReset.model_rebuild(_types_namespace={"ResetMixin": ResetMixin})
Reset.model_rebuild()

__all__ = [
    "CopiedReset",
    "ImplementationReset",
    "IntegerReset",
    "PlatformReset",
    "PreservedReset",
    "Reset",
    "ResetMixin",
    "ResetValue",
    "ResetValueField",
    "parse_reset_value",
]
