"""Events: the classes, the event codes, the frame header, the frame types and the error-code layouts."""

from __future__ import annotations

from typing import Any

from bedrock.collection import Collection
from bedrock.document.layout import named, render_layout, title
from bedrock.event import OWN, Event
from bedrock.event.error_code import ErrorCode
from bedrock.event.event_class import EventClass
from bedrock.event.frame import EventFrame, FramePackedSlot
from bedrock.event.frame_type import FrameType
from bedrock.event.saved_pc import SavedPc
from bedrock.generator.document import Render
from bedrock.generator.latex import escape
from bedrock.isa import IsaSpec
from bedrock.register import role_register
from bedrock.register.role import PROGRAM_COUNTER
from bedrock.slot.named import NamedSlot
from bedrock.slot_record.slot import RegisterSlot

SAVED_PC_WORDS = {
    SavedPc.INSTRUCTION: "Instruction",
    SavedPc.FOLLOWING: "Next instruction",
    SavedPc.FAILED_DELIVERY: "Failed event",
    SavedPc.ERROR_CODE: "Error code",
}


def classes(render: Render, declared: Collection[Any, EventClass]) -> str:
    """Each class: its value, its name, how its selectors are assigned and the frame type of its events, which a class
    whose selectors this specification assigns leaves to each event.
    """
    rows = [(event_class, event_class.shared_frame_type()) for event_class in declared]
    return render.template("event_classes.tex.j2", rows=rows)


def events(render: Render, declared: Collection[Any, EventClass], spec: IsaSpec) -> str:
    """Each event of every unit with a fixed code, in code order, with its frame type and error-code layout."""
    names = {unit.path: "" if unit is spec.base else unit.name for unit in spec.units}
    rows = [
        (event_class.code(event), event, event.error_layout, names[spec.registry.origin(event.path)])
        for event_class in declared
        for event in event_class.declared_events()
    ]
    counter = role_register(spec.registry, PROGRAM_COUNTER)
    return render.template(
        "events.tex.j2", rows=sorted(rows, key=lambda row: row[0]), saved_pc=SAVED_PC_WORDS, counter=counter
    )


def frame(render: Render, header: EventFrame) -> str:
    """The frame header: the slot diagram, the slot table and the layout of each packed slot."""
    placed, _ = header.layout()
    slots = [_slot(render, place.offset, slot) for place, slot in zip(placed, header.slots, strict=True)]
    layouts = [_layout(render, slot) for slot in header.slots if isinstance(slot, FramePackedSlot)]
    return render.template("event_frame.tex.j2", slots=slots, layouts=layouts, payload=list(header.payload_slots))


def _slot(render: Render, offset: int, slot: Any) -> tuple[str, str, str | None, str]:
    """A header slot's offset, its name, the path its row anchors (or None) and its meaning in LaTeX."""
    if isinstance(slot, RegisterSlot):
        assert slot.target is not None and slot.name is not None
        meaning = "Saved " + render.reference(slot.target.path, None, "event frame")
        return f"+0x{offset:02X}", str(slot.name), None, meaning
    assert isinstance(slot, FramePackedSlot | NamedSlot)
    return f"+0x{offset:02X}", slot.name, slot.path, escape(slot.description)


def frame_types(render: Render, declared: Collection[Any, FrameType], spec: IsaSpec) -> str:
    """Each frame type: its code, its payload slots, the payload bytes and the frame size it allocates."""
    header = spec.registry.one(EventFrame)
    _, header_bytes = header.layout()
    rows = [(frame_type, frame_type.frame_size(header_bytes)) for frame_type in declared]
    return render.template("event_frame_types.tex.j2", rows=rows)


def error_codes(render: Render, declared: Collection[Any, ErrorCode], spec: IsaSpec) -> str:
    """Each error-code layout that several events share, with the events that use it."""
    users = _users(spec)
    return "\n".join(_error_code(render, layout, users.get(layout.path, [])) for layout in declared)


def own_error_codes(render: Render, declared: Collection[Any, EventClass]) -> str:
    """Each error-code layout that one event declares for itself."""
    found = [
        (event, layout)
        for event_class in declared
        for event in event_class.declared_events()
        if (layout := event.error_layout) is not None and event.error_code == OWN
    ]
    return "\n".join(_error_code(render, layout, [event]) for event, layout in found)


def _users(spec: IsaSpec) -> dict[str, list[Event]]:
    found: dict[str, list[Event]] = {}
    for entity in spec.registry.all(Event):
        if (layout := entity.error_layout) is not None:
            found.setdefault(layout.path, []).append(entity)
    return found


def _error_code(render: Render, layout: ErrorCode, users: list[Event]) -> str:
    return render.template(
        "event_error_code.tex.j2",
        heading=title(layout.name),
        layout=layout,
        users=users,
        diagram=_layout(render, layout),
    )


def _layout(render: Render, owner: FramePackedSlot | ErrorCode) -> str:
    """The diagram and field table of a slot or an error code, which always declares its layout."""
    if owner.layout is None:
        raise ValueError(f"{owner.path} has no layout")
    return render_layout(render, named(owner, "Slot"), owner.layout, dict(owner.fields.labelled()))
