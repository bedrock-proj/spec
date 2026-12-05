"""Unit tests for Event, EventClass, Frame, FrameType, and ErrorCode models."""

from __future__ import annotations

from pathlib import Path as FsPath

import pytest
from pydantic import ValidationError

from bedrock.declaration.entity import Entity
from bedrock.declaration.error import LoadError
from bedrock.declaration.key.name import Name
from bedrock.declaration.kind import Kind
from bedrock.declaration.path import Path
from bedrock.declaration.reference import Ref
from bedrock.declaration.source import read_yaml
from bedrock.declaration.specification import Spec, load_directory, load_file, read_listing, resolve_references
from bedrock.event import OWN, Event, SavedPc
from bedrock.event.classes import EventClass, SelectorPolicy
from bedrock.event.error_code import ErrorCode
from bedrock.event.frame import Frame
from bedrock.event.frame.field.code import EventCodeField
from bedrock.event.frame.type import FrameType
from bedrock.register import Register
from bedrock.register.group import RegisterGroup
from bedrock.size import Size, load_size_declaration
from bedrock.value_table import Row, ValueTable

SPEC_ROOT = FsPath(__file__).resolve().parents[3]


class _Spec(Spec):
    pass


def _seed_registers(spec: Spec) -> int:
    assert load_size_declaration(spec, "isa", Path.parse("isa")) is not None
    slot_bytes = spec.require(Path.parse("isa/SIZE#Q"), Size).bytes
    for group_name, width, members in (
        ("SPECIAL", 64, ("PC", "SP")),
        ("SEGMENT", 64, ("CS", "DS", "SS", "XS")),
        ("STATE", 16, ("FLAGS", "STATUS")),
        ("HIDDEN", 1, ("DFA",)),
    ):
        group = RegisterGroup.model_validate({"name": group_name, "width": width, "encoded": False})
        group.bind_location(Path.parse(f"isa/registers/{group_name}"), "g.yaml", Path.parse("isa"))
        spec.register(group)
        for name in members:
            reg = Register.model_validate({"name": name})
            reg.bind_location(group.path.child(name), "r.yaml", Path.parse("isa"))
            spec.register(reg)
            group.members.add(reg, Name(name))
    return slot_bytes


def _load_real_events(spec: Spec) -> tuple[Frame, list[FrameType], list[ErrorCode], list[EventClass]]:
    frame = load_file(spec, Kind(model=Frame, file="frame.yaml", path_segment=""), "isa/event", Path.parse("isa/event"))
    assert frame is not None
    frame.bind_location(Path.parse("isa/event/FRAME"), frame.source_file, frame.owner_path)
    spec.entities[frame.path] = frame  # re-key under identifier FRAME
    frame.register_slots(spec)

    frame_types = load_directory(
        spec, Kind(model=FrameType, plural="frame_types", noun="frame_type"), "isa/event", Path.parse("isa/event")
    )
    error_codes = load_directory(
        spec, Kind(model=ErrorCode, plural="error_codes", noun="error_code"), "isa/event", Path.parse("isa/event")
    )
    for ec in error_codes:
        ec.register_fields(spec)
        ec_dir = FsPath(ec.source_file).parent.as_posix()
        for vt in ec.value_tables:
            loaded_vt = load_file(
                spec, Kind(model=ValueTable[Row], file=f"{vt}.yaml", path_segment=""), ec_dir, ec.path
            )
            assert loaded_vt is not None
            loaded_vt.register_rows(spec)

    classes = load_directory(
        spec, Kind(model=EventClass, plural="classes", noun="class"), "isa/event", Path.parse("isa/event")
    )
    for ec_cls in classes:
        if ec_cls.selector_policy is SelectorPolicy.FIXED:
            cls_dir = FsPath(ec_cls.source_file).parent.as_posix()
            for ev_dir_name in read_listing(spec.root, f"{cls_dir}/event.yaml"):
                ev_rel = f"{cls_dir}/{ev_dir_name}/event.yaml"
                ev_data = read_yaml(spec.root, ev_rel)
                assert isinstance(ev_data, dict)
                ev = Event.model_validate(ev_data)
                ev.bind_location(ec_cls.path.child(ev.identity), ev_rel, Path.parse("isa"))
                spec.register(ev)
                ec_cls.events.add(ev, Name(ev.identity))
                if ev.error_code == OWN:
                    own_ec = load_file(
                        spec,
                        Kind(model=ErrorCode, file="error_code.yaml", path_segment=""),
                        f"{cls_dir}/{ev_dir_name}",
                        ev.path,
                    )
                    assert own_ec is not None
                    own_ec.register_fields(spec)
                    own_dir = FsPath(own_ec.source_file).parent.as_posix()
                    for vt in own_ec.value_tables:
                        loaded_vt = load_file(
                            spec, Kind(model=ValueTable[Row], file=f"{vt}.yaml", path_segment=""), own_dir, own_ec.path
                        )
                        assert loaded_vt is not None
                        loaded_vt.register_rows(spec)
                    ev.bind_own_error_code(own_ec)

    resolve_references(spec)
    return frame, list(frame_types), list(error_codes), list(classes)


def test_load_real_events_and_derived_frame_sizes() -> None:
    spec = _Spec(SPEC_ROOT, Path.parse("isa"))
    slot_bytes = _seed_registers(spec)
    word_bits = spec.require(Path.parse("isa/SIZE#Q"), Size).bits
    frame, frame_types, error_codes, classes = _load_real_events(spec)

    frame.check_slots(spec, slot_bytes)
    assert frame.place().size == 8 * slot_bytes
    assert isinstance(spec.get(Path.parse("isa/event/FRAME#FRAME_CONTROL.FRAME_SIZE")), Entity)

    for ft in frame_types:
        ft.check(frame, slot_bytes)
    by_ft = {ft.identity: ft for ft in frame_types}
    assert by_ft["BASIC"].frame_size(frame, slot_bytes) == 8
    assert by_ft["ERROR"].frame_size(frame, slot_bytes) == 10
    assert by_ft["PAGE"].frame_size(frame, slot_bytes) == 12
    assert by_ft["AUXILIARY"].frame_size(frame, slot_bytes) == 12

    for ec in error_codes:
        ec.check_layout(word_bits)

    code_bits = frame.header_field_width(EventCodeField)
    assert code_bits == 32
    for ec_cls in classes:
        ec_cls.check_events(
            event_listing_present=(SPEC_ROOT / FsPath(ec_cls.source_file).parent / "event.yaml").is_file(),
            event_code_bits=code_bits,
        )

    align_fault = spec.require(Path.parse("isa/event/classes/EXCEPTION/ALIGNMENT_FAULT"), Event)
    assert align_fault.code == 0x00000025

    mc = spec.require(Path.parse("isa/event/classes/EXCEPTION/MACHINE_CHECK"), Event)
    assert mc.code == 0x0000007C
    assert mc.error_layout is not None
    mc.error_layout.check_layout(word_bits)


def test_event_validation_rejects_bad_policy_width_and_payload_mismatch() -> None:
    with pytest.raises(ValidationError, match="requires frame_type"):
        EventClass.model_validate({"name": "BAD_INT", "value": 1, "selector_policy": "identity"})

    with pytest.raises(ValidationError, match="cannot declare a class-wide frame_type"):
        EventClass.model_validate(
            {"name": "BAD_EXC", "value": 0, "selector_policy": "fixed", "frame_type": "isa/event/frame_types/BASIC"}
        )

    ft_page = FrameType.model_validate({"name": "PAGE", "code": 2, "payload_slots": ["isa/event/FRAME#ERROR_CODE"]})
    ft_page.bind_location(Path.parse("isa/event/frame_types/PAGE"), "ft.yaml", Path.parse("isa"))
    ev = Event.model_validate(
        {"name": "BAD_EV", "selector": 1, "frame_type": "isa/event/frame_types/PAGE", "saved_pc": SavedPc.INSTRUCTION}
    )
    ev.bind_location(Path.parse("isa/event/classes/EXCEPTION/BAD_EV"), "ev.yaml", Path.parse("isa"))
    ev.frame_type = Ref(ft_page.path)
    ev.frame_type.resolve(ft_page)

    exc_cls = EventClass.model_validate({"name": "EXCEPTION", "value": 0, "selector_policy": "fixed"})
    exc_cls.bind_location(Path.parse("isa/event/classes/EXCEPTION"), "cls.yaml", Path.parse("isa"))
    exc_cls.events.add(ev, Name(ev.identity))
    with pytest.raises(LoadError, match="error_code exactly when frame_type has payload"):
        exc_cls.check_events(event_listing_present=True, event_code_bits=32)
