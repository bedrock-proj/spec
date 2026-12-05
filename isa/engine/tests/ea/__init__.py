"""Unit tests for EA profiles, addressing, role-based default segments, and forms (D5, D6)."""

from __future__ import annotations

from pathlib import Path as FsPath

import pytest
from pydantic import ValidationError

from bedrock.declaration.error import LoadError
from bedrock.declaration.key import Name
from bedrock.declaration.path import Path
from bedrock.declaration.specification import resolve_references
from bedrock.ea import Form, ImmediateForm, MemoryForm, Profile, ScaleUpdate, SegmentField, SegmentRegister
from bedrock.role import Role
from bedrock.specification import load_isa

SPEC_ROOT = FsPath(__file__).resolve().parents[3]


def test_real_ea_profile_and_role_default_segments() -> None:
    isa = load_isa(SPEC_ROOT, include_extensions=False)
    profile = isa.require(Path.parse("isa/EA"), Profile)

    assert profile.compact_bits == 7
    assert len(profile.all_forms) > 0
    abs_form = isa.require(Path.parse("isa/EA/ABS"), MemoryForm)
    assert abs_form.role is Role.ABSOLUTE

    cs = isa.register_by_role(Role.CODE_SEGMENT)
    ss = isa.register_by_role(Role.STACK_SEGMENT)
    ds = isa.register_by_role(Role.DATA_SEGMENT)

    pc_disp = isa.require(Path.parse("isa/EA/PCDISP"), Form).memory_address()
    sp_form = isa.require(Path.parse("isa/EA/SP"), Form).memory_address()
    gpr_form = isa.require(Path.parse("isa/EA/GPR"), Form).memory_address()
    segbase_form = isa.require(Path.parse("isa/EA/SEGBASE"), Form).memory_address()

    assert pc_disp is not None and pc_disp.default_segment(isa) == SegmentRegister(cs)
    assert sp_form is not None and sp_form.default_segment(isa) == SegmentRegister(ss)
    assert gpr_form is not None and gpr_form.default_segment(isa) == SegmentRegister(ds)
    assert isinstance(segbase_form.default_segment(isa) if segbase_form is not None else None, SegmentField)


def test_ea_validation_rejects_bad_update_rule_and_overlapping_variants() -> None:
    with pytest.raises(ValidationError, match="unknown EA update rule"):
        Profile.with_update_rules({"scale": ScaleUpdate()}).model_validate(
            {
                "name": "EA",
                "description": "Bad.",
                "compact_bits": 7,
                "default_event": "isa/event/classes/EXCEPTION/INVALID_ADDRESSING_FORM",
                "update": {"base": "scale", "index": "missing_rule"},
            }
        )

    isa = load_isa(SPEC_ROOT, include_extensions=False)
    profile = isa.require(Path.parse("isa/EA"), Profile)
    dup_form = ImmediateForm.model_validate(
        {
            "name": "DUP_IMM",
            "title": "Duplicate Immediate",
            "kind": "immediate",
            "description": "Duplicate encoding.",
            "fields": {"d": {"name": "size", "kind": "size", "table": "isa/SIZE#SIZE_BWLQ"}},
            "variants": [{"encoding": "00111dd"}],
        }
    )
    dup_form.bind_location(Path.parse("isa/EA/DUP_IMM"), "dup.yaml", profile.path)
    isa.register(dup_form)
    resolve_references(isa)
    profile.forms.add(dup_form, Name(dup_form.identity))
    with pytest.raises(LoadError, match="overlaps"):
        profile.check(isa, isa.address_bits)
