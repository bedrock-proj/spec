"""Unit tests for CFI extension models (`LandingInstructions`, augments on `UINFO` and `FRAME`)."""

from __future__ import annotations

from pathlib import Path as FsPath

from bedrock.cfi.landing import LandingInstructions
from bedrock.control_register import ControlRegister
from bedrock.declaration.path import Path
from bedrock.event.frame import Frame
from bedrock.record.slot.packed import PackedSlot
from bedrock.specification import load_isa

SPEC_ROOT = FsPath(__file__).resolve().parents[5]


def test_cfi_extension_models_from_real_isa() -> None:
    isa = load_isa(SPEC_ROOT, include_extensions=True)

    landing = isa.require(Path.parse("isa/extensions/CFI/LANDING"), LandingInstructions)
    assert [inst.target.identity for inst in landing.instructions] == ["BKPT", "CFILAND"]

    uinfo = isa.require(Path.parse("isa/control_registers/UINFO"), ControlRegister)
    assert uinfo.layout is not None
    assert "SAVED_LANDING_PENDING" in {fld.identity for fld in uinfo.layout.fields.elements}

    frame: Frame = isa.frame()
    ctrl = next(slot for slot in frame.slots if isinstance(slot, PackedSlot) and slot.identity == "FRAME_CONTROL")
    assert ctrl.layout is not None
    assert "SAVED_LANDING_PENDING" in {fld.identity for fld in ctrl.layout.fields.elements}
