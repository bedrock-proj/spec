"""Architectural `EventClass` declarations owning events or selector policy (D5, D7)."""

from __future__ import annotations

from enum import StrEnum
from typing import Self

from pydantic import ConfigDict, model_validator
from pydantic import Field as PydanticField

from bedrock.declaration.collection import Collection, empty_collection
from bedrock.declaration.entity import Entity
from bedrock.declaration.error import LoadError
from bedrock.declaration.key.name import Name
from bedrock.declaration.reference import Ref
from bedrock.event import OWN, SELECTOR_BITS, Event
from bedrock.event.error_code import ErrorCode
from bedrock.event.frame.type import FrameType


class SelectorPolicy(StrEnum):
    """How event selectors within an `EventClass` are determined."""

    FIXED = "fixed"
    IDENTITY = "identity"
    SOURCE = "source"


class EventClass(Entity):
    """Class of architectural events (`event/classes/<class>/class.yaml`)."""

    model_config = ConfigDict(extra="forbid", arbitrary_types_allowed=True)

    value: int = PydanticField(ge=0)
    selector_policy: SelectorPolicy
    frame_type: Ref[FrameType] | None = None
    events: Collection[Name, Event] = PydanticField(default_factory=lambda: empty_collection("events", Event))

    @model_validator(mode="after")
    def _validate_policy_shape(self) -> Self:
        if self.selector_policy is SelectorPolicy.FIXED:
            if self.frame_type is not None:
                raise ValueError("fixed-selector event class cannot declare a class-wide frame_type")
        elif self.frame_type is None:
            raise ValueError(f"event class with selector_policy={self.selector_policy.value!r} requires frame_type")
        return self

    @property
    def is_architectural_name(self) -> bool:
        return True

    @property
    def number(self) -> int:
        return self.value

    def code(self, event: Event) -> int:
        """Compute full event code `(class.value << 24) | event.selector`."""
        return (self.value << SELECTOR_BITS) | event.selector

    def shared_frame_type(self) -> FrameType | None:
        """Return the class-wide `FrameType` when `frame_type` is declared at the class level."""
        return self.frame_type.target if self.frame_type is not None else None

    def own_error_code_events(self) -> tuple[tuple[Event, ErrorCode], ...]:
        """Return `(Event, ErrorCode)` pairs for member events declaring `error_code: own`."""
        found: list[tuple[Event, ErrorCode]] = []
        for ev in self.events:
            layout = ev.error_layout
            if layout is not None and ev.error_code == OWN:
                found.append((ev, layout))
        return tuple(found)

    def check_events(self, *, event_listing_present: bool, event_code_bits: int) -> None:
        """Validate class code width, selector uniqueness, error code consistency, and policy constraints."""
        class_bits = event_code_bits - SELECTOR_BITS
        if class_bits <= 0 or self.value >= 1 << class_bits:
            raise LoadError(f"{self.path}: class value {self.value} does not fit in {class_bits} bits")

        if self.selector_policy is SelectorPolicy.FIXED:
            seen_selectors: dict[int, Event] = {}
            for event in self.events:
                if event.selector in seen_selectors:
                    other = seen_selectors[event.selector]
                    raise LoadError(
                        f"{event.path}: duplicate selector {event.selector:#08x} already used by {other.path}"
                    )
                seen_selectors[event.selector] = event
                event.bind_class_value(self.value)
                if event.error_code == OWN and event.error_layout is None:
                    raise LoadError(f"{event.path}: error_code is 'own' but no own error code layout was attached")
                has_payload = bool(event.frame_type.target.payload_slots)
                has_error = event.error_layout is not None
                if has_payload != has_error:
                    raise LoadError(f"{event.path}: event must have an error_code exactly when frame_type has payload")
            return

        assert self.frame_type is not None
        if event_listing_present or len(self.events) > 0:
            raise LoadError(f"{self.path}: only selector_policy='fixed' classes may declare events")
        if self.frame_type.target.payload_slots:
            raise LoadError(f"{self.path}: supplied-selector class frame_type cannot carry payload slots")
