"""Event classes (U-145): event/classes/<class>/class.yaml. How a class's selectors are given decides its type: this
specification assigns them to the events the class declares, or the event source supplies them.
"""

from __future__ import annotations

from abc import abstractmethod
from pathlib import PurePosixPath
from typing import Any, ClassVar, Literal, get_args

from pydantic import Field

from bedrock.collection import Collection
from bedrock.collection.layout.directory import DirectoryLayout
from bedrock.entity import Entity
from bedrock.errors import LoadError
from bedrock.event import Event
from bedrock.event.frame_type import FrameType
from bedrock.key.keys import Keys
from bedrock.key.name import Name
from bedrock.key.number import Number
from bedrock.key.scope import CollectionScope
from bedrock.loader.context import LoadContext
from bedrock.ref import Ref
from bedrock.unit.scope import EventName

# The width of an event selector, the low bits of an event code (U-142): the key width of a declared event and the
# shift of the class above it.
SelectorBits = Literal[24]
SELECTOR_BITS: int = get_args(SelectorBits)[0]


class EventClass(Entity):
    """A class of events, one of the subtypes below. value is the class, in the bits of an event code above the
    selector.
    """

    value: int
    description: str

    @property
    def number(self) -> int:
        return self.value

    def code(self, event: Event) -> int:
        """The 32-bit event code: the class in the high byte, the selector below (U-142)."""
        return self.value << SELECTOR_BITS | event.selector

    @abstractmethod
    def declared_events(self) -> list[Event]:
        """The events the class declares, each with its own selector."""

    @abstractmethod
    def shared_frame_type(self) -> FrameType | None:
        """The frame type of all the class's events, or None when each event gives its own."""

    @abstractmethod
    def check(self, context: LoadContext) -> None:
        """Checks that need resolved references."""

    @classmethod
    def select(cls, data: Any, parent: Any, context: LoadContext, origin: str, relative: str) -> type[EventClass]:
        """The class type whose selector_policy values hold the one data writes."""
        policy = data.get("selector_policy") if isinstance(data, dict) else None
        types: dict[str, type[EventClass]] = {
            value: chosen
            for chosen in (AssignedClass, SuppliedClass)
            for value in get_args(chosen.model_fields["selector_policy"].annotation)
        }
        if policy not in types:
            raise LoadError(f"{relative}: selector_policy {policy!r} is not one of {', '.join(types)}")
        return types[policy]


class AssignedClass(EventClass):
    """A class whose selectors this specification assigns: its events are its member directories, listed by
    event.yaml in the class directory, and each event gives its frame type.
    """

    children: ClassVar = {"events": DirectoryLayout("", "event", "event", required=False)}

    selector_policy: Literal["fixed"]
    events: Collection[Keys[Name[EventName], Number[SelectorBits, CollectionScope]], Event] = Field(
        default_factory=lambda: Collection((), ())
    )

    def declared_events(self) -> list[Event]:
        return list(self.events)

    def shared_frame_type(self) -> FrameType | None:
        return None

    def check(self, context: LoadContext) -> None:
        for event in self.events:
            if bool(event.frame_type.get().payload_slots) != (event.error_layout is not None):
                raise LoadError(f"{event.path}: an event has an error code exactly when its frame type has a payload")


class SuppliedClass(EventClass):
    """A class whose event source supplies the selectors: the posted interrupt identity, or the source's own. It
    declares no events, and frame_type, without a payload, is the frame type of all its events.
    """

    selector_policy: Literal["identity", "source"]
    frame_type: Ref[FrameType]

    def declared_events(self) -> list[Event]:
        return []

    def shared_frame_type(self) -> FrameType | None:
        return self.frame_type.get()

    def check(self, context: LoadContext) -> None:
        if self.frame_type.get().payload_slots:
            raise LoadError(f"{self.path}: the frame type of a class without events has no payload")
        listing = PurePosixPath(self.source_file).parent / "event.yaml"
        if context.exists(str(listing)):
            raise LoadError(f"{self.path}: only a class whose selectors this specification assigns declares events")
