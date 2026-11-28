from __future__ import annotations

from enum import StrEnum
from typing import ClassVar, Literal

from pydantic import Field

from bedrock.collection import Collection
from bedrock.collection.layout.directory import DirectoryLayout
from bedrock.entity import Entity
from bedrock.event import Event
from bedrock.event.frame_type import FrameType
from bedrock.key.keys import Keys
from bedrock.key.name import Name
from bedrock.key.number import Number
from bedrock.key.scope import CollectionScope
from bedrock.ref import Ref
from bedrock.unit.scope import EventName

CLASS_SHIFT = 24


class SelectorPolicy(StrEnum):
    """fixed: this specification assigns the selectors; identity and source: the event source supplies them."""

    FIXED = "fixed"
    IDENTITY = "identity"
    SOURCE = "source"


class EventClass(Entity):
    """event/classes/<class>/class.yaml (U-145). The events of a fixed-selector class are its member directories,
    listed by event.yaml in the class directory. A class whose source supplies the selectors declares no events and
    gives the frame type of all its events.
    """

    children: ClassVar = {"events": DirectoryLayout("", "event", "event", required=False)}

    value: int
    description: str
    selector_policy: SelectorPolicy
    frame_type: Ref[FrameType] | None = None
    events: Collection[Keys[Name[EventName], Number[Literal[24], CollectionScope]], Event] = Field(
        default_factory=lambda: Collection((), ())
    )

    @property
    def number(self) -> int:
        return self.value

    def code(self, event: Event) -> int:
        """The 32-bit event code: the class in the high byte, the selector below (U-142)."""
        return self.value << CLASS_SHIFT | event.selector
