"""Event kinds: event/classes/ holds the event classes and their events, event/frame.yaml is the frame,
event/frame_types/ and event/error_codes/ hold the frame types and the error codes several events share.
"""

from __future__ import annotations

from typing import Any, Literal

from bedrock.collection import Collection
from bedrock.collection.layout.directory import DirectoryLayout
from bedrock.errors import LoadError
from bedrock.event.error_code import ErrorCode
from bedrock.event.event_class import EventClass, SelectorPolicy
from bedrock.event.frame import EventFrame
from bedrock.event.frame_type import FrameType
from bedrock.key.keys import Keys
from bedrock.key.name import Name
from bedrock.key.number import Number
from bedrock.key.scope import CollectionScope
from bedrock.loader.context import LoadContext
from bedrock.loader.kind import CollectionKind, DeclarationKind
from bedrock.register.width import WidthRule
from bedrock.unit import Unit


def frame_of(context: LoadContext) -> EventFrame:
    frames = [entity for entity in context.registry if isinstance(entity, EventFrame)]
    if len(frames) != 1:
        raise LoadError(f"one event frame is declared, not {[frame.path for frame in frames]}")
    return frames[0]


class EventFrameKind(DeclarationKind[Unit, EventFrame]):
    def check(self, context: LoadContext, unit: Unit, frame: EventFrame) -> None:
        frame.check_slots(context, context.visible_members(WidthRule, unit.path))


class FrameTypeKind(CollectionKind[Unit, FrameType]):
    def check(self, context: LoadContext, unit: Unit, types: Collection[Any, FrameType]) -> None:
        frame = frame_of(context)
        header = frame.layout()[1]
        size_bits, type_bits = frame.meta_field_width("frame_size"), frame.meta_field_width("frame_type")
        for frame_type in types:
            for slot in frame_type.payload_slots:
                if slot.get() not in frame.payload_slots:
                    raise LoadError(f"{frame_type.path}: {slot.path} is not a payload slot of {frame.path}")
            if frame_type.frame_size(header) >= 1 << size_bits:
                raise LoadError(f"{frame_type.path}: frame size does not fit {size_bits} bits")
            if frame_type.code >= 1 << type_bits:
                raise LoadError(f"{frame_type.path}: code {frame_type.code} does not fit {type_bits} bits")


class ErrorCodeKind(CollectionKind[Unit, ErrorCode]):
    def check(self, context: LoadContext, unit: Unit, codes: Collection[Any, ErrorCode]) -> None:
        for code in codes:
            code.check_values()


class EventClassKind(CollectionKind[Unit, EventClass]):
    def check(self, context: LoadContext, unit: Unit, classes: Collection[Any, EventClass]) -> None:
        for event_class in classes:
            if event_class.selector_policy is SelectorPolicy.FIXED:
                if event_class.frame_type is not None:
                    raise LoadError(f"{event_class.path}: a fixed-selector class gives frame types in its events")
            else:
                if len(event_class.events):
                    raise LoadError(f"{event_class.path}: only a fixed-selector class declares events")
                if event_class.frame_type is None or event_class.frame_type.get().payload_slots:
                    raise LoadError(f"{event_class.path}: a class without events gives a frame type without payload")
            for event in event_class.events:
                layout = event.error_layout
                if bool(event.frame_type.get().payload_slots) != (layout is not None):
                    raise LoadError(
                        f"{event.path}: an event has an error code exactly when its frame type has a payload"
                    )
                if layout is not None and event.error_code == "own":
                    layout.check_values()


EVENT_CLASSES = EventClassKind(
    "event/classes",
    DirectoryLayout("event/classes", "class", "class"),
    Collection[Keys[Name[CollectionScope], Number[Literal[8], CollectionScope]], EventClass],
)
EVENT_FRAME = EventFrameKind("event_frame", "event/frame.yaml", EventFrame, concept="event")
FRAME_TYPES = FrameTypeKind(
    "event/frame_types",
    DirectoryLayout("event/frame_types", "frame_type", "frame_type"),
    Collection[Keys[Name[CollectionScope], Number[Literal[4], CollectionScope]], FrameType],
)
ERROR_CODES = ErrorCodeKind(
    "event/error_codes",
    DirectoryLayout("event/error_codes", "error_code", "error_code"),
    Collection[Name[CollectionScope], ErrorCode],
)
