"""Unit tests for Record, StateRecord, StackRecord, SlotUnit, and placement."""

from __future__ import annotations

from pathlib import Path as FsPath

import pytest
from pydantic import ValidationError
from ruamel.yaml import YAML

from bedrock.declaration.error import LoadError
from bedrock.declaration.key.name import Name
from bedrock.declaration.kind import Kind
from bedrock.declaration.path import Path
from bedrock.declaration.specification import Spec, load_directory, resolve_references
from bedrock.record.stack import StackRecord
from bedrock.record.state import StateRecord, StateRecordPlace
from bedrock.register import Register
from bedrock.register.group import RegisterGroup
from bedrock.register.width import WidthRule
from bedrock.size import BYTE, Size, load_size_declaration

SPEC_ROOT = FsPath(__file__).resolve().parents[4]


class _Spec(Spec):
    pass


class _VecRule(WidthRule):
    def bits(self, value: int) -> int:
        return value

    def values(self, spec: Spec) -> tuple[int, ...]:
        return (256, 512)

    def symbol_value(self, value: int) -> int:
        return value // BYTE


def _seed_registers(spec: Spec) -> int:
    assert load_size_declaration(spec, "isa", Path.parse("isa")) is not None
    slot_bytes = spec.require(Path.parse("isa/SIZE#Q"), Size).bytes

    groups_and_regs: dict[str, tuple[int, list[str]]] = {
        "GENERAL": (64, [f"R{i}" for i in range(16)]),
        "SEGMENT": (64, ["DS", "CS", "SS", "XS", *(f"GS{i}" for i in range(5))]),
        "SPECIAL": (64, ["PC", "SP"]),
        "STATE": (16, ["FLAGS", "STATUS"]),
        "LINK": (64, ["LPC", "LPA"]),
        "HIDDEN": (1, ["DFA"]),
    }
    for group_name, (width, members) in groups_and_regs.items():
        group = RegisterGroup.model_validate({"name": group_name, "width": width, "encoded": False})
        group.bind_location(Path.parse(f"isa/registers/{group_name}"), "g.yaml", Path.parse("isa"))
        spec.register(group)
        for member in members:
            reg = Register.model_validate({"name": member})
            reg.bind_location(group.path.child(member), "r.yaml", Path.parse("isa"))
            spec.register(reg)
            group.members.add(reg, Name(member))
    return slot_bytes


def test_load_real_state_and_stack_records() -> None:
    spec = _Spec(SPEC_ROOT, Path.parse("isa"))
    slot_bytes = _seed_registers(spec)

    user_rec = StateRecord.model_validate(
        YAML(typ="safe").load((SPEC_ROOT / "isa/state_records/user.yaml").read_text())
    )
    user_rec.place_kind = StateRecordPlace.USER
    user_rec.bind_location(Path.parse("isa/state_records/USER"), "isa/state_records/user.yaml", Path.parse("isa"))
    spec.register(user_rec)

    sup_rec = StateRecord.model_validate(
        YAML(typ="safe").load((SPEC_ROOT / "isa/state_records/supervisor.yaml").read_text())
    )
    sup_rec.place_kind = StateRecordPlace.SUPERVISOR
    sup_rec.bind_location(
        Path.parse("isa/state_records/SUPERVISOR"), "isa/state_records/supervisor.yaml", Path.parse("isa")
    )
    spec.register(sup_rec)
    sup_rec.register_slots(spec)

    stack_records = load_directory(
        spec,
        Kind(model=StackRecord, plural="stack_records", noun="stack_record"),
        "isa",
        Path.parse("isa"),
    )
    for rec in stack_records:
        rec.register_slots(spec)

    resolve_references(spec)

    user_rec.check_slots(spec, slot_bytes)
    assert len(user_rec.units) == 24
    user_place = user_rec.place()
    assert user_place.size == 24 * slot_bytes

    sup_rec.check_slots(spec, slot_bytes)
    assert sup_rec.place().size == slot_bytes

    for rec in stack_records:
        rec.check_slots(spec, slot_bytes)
    long_ret = spec.require(Path.parse("isa/stack_records/LONG_RETURN"), StackRecord)
    assert long_ret.place().size == 2 * slot_bytes


def test_dynamic_width_rule_placement_and_validation_errors() -> None:
    spec = _Spec(SPEC_ROOT, Path.parse("isa"))
    slot_bytes = _seed_registers(spec)

    vec_group = RegisterGroup.with_width_rules({"VEC": _VecRule("VEC")}).model_validate(
        {"name": "VEC", "width": "VEC", "encoded": True}
    )
    vec_group.bind_location(Path.parse("isa/registers/VEC"), "g.yaml", Path.parse("isa"))
    spec.register(vec_group)
    for i in range(4):
        reg = Register.model_validate({"name": f"V{i}", "encoding": i})
        reg.bind_location(vec_group.path.child(reg.identity), "r.yaml", Path.parse("isa"))
        spec.register(reg)
        vec_group.members.add(reg, Name(reg.identity))

    dyn_rec = StateRecord.model_validate(
        {
            "identifier": "DYN",
            "name": "dynamic record",
            "align": 64,
            "slots": [
                {
                    "name": "PRESENCE",
                    "layout": "_" * 60 + "VVVV",
                    "fields": {
                        "V": {"name": "V", "kind": "presence", "slots": {"start": "V0", "end": "V3"}, "initial": 0}
                    },
                },
                {
                    "registers": {"start": "isa/registers/VEC/V0", "end": "isa/registers/VEC/V3"},
                    "align": 64,
                },
            ],
        }
    )
    dyn_rec.bind_location(Path.parse("isa/state_records/DYN"), "dyn.yaml", Path.parse("isa"))
    spec.register(dyn_rec)
    dyn_rec.register_slots(spec)
    resolve_references(spec)

    dyn_rec.check_slots(spec, slot_bytes)
    p256 = dyn_rec.place(256)
    assert p256.slots[1].offset == 64
    assert p256.slots[0].offset + p256.slots[0].size == 8
    assert p256.size == 64 + 4 * (256 // BYTE)

    bad_presence = StateRecord.model_validate(
        {
            "identifier": "BAD_PRES",
            "name": "bad presence",
            "align": 8,
            "slots": [
                {"register": "isa/registers/GENERAL/R0"},
                {
                    "name": "PRESENCE",
                    "layout": "_" * 62 + "VV",
                    "fields": {
                        "V": {"name": "V", "kind": "presence", "slots": {"start": "R0", "end": "R0"}, "initial": 0}
                    },
                },
            ],
        }
    )
    bad_presence.bind_location(Path.parse("isa/state_records/BAD_PRES"), "bad.yaml", Path.parse("isa"))
    spec.register(bad_presence)
    resolve_references(spec)
    with pytest.raises(LoadError, match="2 presence bits for 1 slot units"):
        bad_presence.check_slots(spec, slot_bytes)

    with pytest.raises(ValidationError, match="unsupported record slot entry"):
        StateRecord.model_validate(
            {"name": "BAD", "align": 8, "slots": [{"name": "ONLY_WORD", "description": "No layout or reg"}]}
        )
