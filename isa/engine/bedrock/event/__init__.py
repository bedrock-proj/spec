"""Architectural `Event` declarations and 32-bit event code calculation (D5, D7)."""

from __future__ import annotations

from enum import StrEnum
from typing import Literal

from pydantic import Field as PydanticField
from pydantic import PrivateAttr

from bedrock.declaration.entity import Entity
from bedrock.declaration.error import LoadError
from bedrock.declaration.reference import Ref
from bedrock.event.error_code import ErrorCode
from bedrock.event.frame.type import FrameType

OWN = "own"
SELECTOR_BITS = 24


class SavedPc(StrEnum):
    """Architectural `SAVED_PC` value recorded when taking a fixed-selector exception."""

    INSTRUCTION = "instruction"
    FOLLOWING = "following"
    FAILED_DELIVERY = "failed_delivery"
    ERROR_CODE = "error_code"


class Event(Entity):
    """Fixed-selector event declared inside an `EventClass` (`selector_policy: fixed`)."""

    selector: int = PydanticField(ge=0, lt=1 << SELECTOR_BITS)
    frame_type: Ref[FrameType]
    saved_pc: SavedPc
    error_code: Literal["own"] | Ref[ErrorCode] | None = PydanticField(default=None, union_mode="left_to_right")

    _own_error_code: ErrorCode | None = PrivateAttr(default=None)
    _class_value: int | None = PrivateAttr(default=None)

    @property
    def is_architectural_name(self) -> bool:
        return True

    @property
    def number(self) -> int:
        return self.selector

    @property
    def error_layout(self) -> ErrorCode | None:
        """Return the resolved `ErrorCode` layout (shared ref or event-local `own`), if any."""
        if self.error_code == OWN:
            return self._own_error_code
        return self.error_code.target if isinstance(self.error_code, Ref) else None

    @property
    def code(self) -> int:
        """Computed architectural event code `(class_value << 24) | selector` (D7)."""
        if self._class_value is None:
            raise LoadError(f"{self.path}: event class value has not been bound")
        return (self._class_value << SELECTOR_BITS) | self.selector

    def bind_own_error_code(self, error_code: ErrorCode) -> None:
        """Attach the co-located `error_code.yaml` layout for `error_code: own`."""
        if self.error_code != OWN:
            raise LoadError(f"{self.path}: cannot bind own error code when error_code={self.error_code!r}")
        self._own_error_code = error_code

    def bind_class_value(self, class_value: int) -> None:
        """Bind enclosing `EventClass.value` for `Event.code` calculation."""
        self._class_value = class_value
