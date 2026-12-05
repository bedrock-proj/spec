"""Unit tests for ControlRegister loading, selectors, access modes, formats, and layout checks."""

from __future__ import annotations

from pathlib import Path as FsPath

import pytest
from pydantic import ValidationError

from bedrock.control_register import Access, ControlRegister, check_control_registers
from bedrock.declaration.error import LoadError
from bedrock.declaration.kind import Kind
from bedrock.declaration.path import Path
from bedrock.declaration.specification import Spec, load_directory, load_file, resolve_references
from bedrock.layout.format import Format
from bedrock.size import Size, load_size_declaration
from bedrock.value_table import Row, ValueTable

SPEC_ROOT = FsPath(__file__).resolve().parents[3]


class _Spec(Spec):
    pass


def test_load_real_control_registers() -> None:
    spec = _Spec(SPEC_ROOT, Path.parse("isa"))
    assert load_size_declaration(spec, "isa", Path.parse("isa")) is not None
    word_bits = spec.require(Path.parse("isa/SIZE#Q"), Size).bits

    for fmt in load_directory(
        spec, Kind(model=Format, plural="formats", noun="format"), "isa/registers", Path.parse("isa/registers")
    ):
        fmt.register_fields(spec)

    regs = load_directory(
        spec,
        Kind(model=ControlRegister, plural="control_registers", noun="control_register"),
        "isa",
        Path.parse("isa"),
    )
    for reg in regs:
        reg.register_fields(spec)
        reg_dir = FsPath(reg.source_file).parent.as_posix()
        for vt in reg.value_tables:
            table = load_file(spec, Kind(model=ValueTable[Row], file=f"{vt}.yaml", path_segment=""), reg_dir, reg.path)
            assert table is not None
            table.register_rows(spec)

    resolve_references(spec)
    check_control_registers(regs, word_bits)
    assert len(regs) == 33

    ptcr = spec.require(Path.parse("isa/control_registers/PTCR"), ControlRegister)
    assert ptcr.selector == 0x0000
    assert ptcr.access is Access.READ_WRITE
    assert ptcr.effective_layout is not None and ptcr.effective_layout.width == word_bits

    ucs = spec.require(Path.parse("isa/control_registers/UCS"), ControlRegister)
    assert ucs.effective_layout is not None and ucs.effective_layout.width == word_bits

    itop = spec.require(Path.parse("isa/control_registers/ITOP"), ControlRegister)
    assert itop.access is Access.READ_ONLY


def test_control_register_validation_rejects_bad_selector_width_and_duplicates() -> None:
    with pytest.raises(ValidationError):
        ControlRegister.model_validate({"name": "BAD", "selector": 1 << 16})

    r1 = ControlRegister.model_validate({"name": "A", "selector": 1, "layout": "AA", "fields": {"A": {"name": "F"}}})
    r1.bind_location(Path.parse("isa/control_registers/A"), "a.yaml", Path.parse("isa"))
    with pytest.raises(LoadError, match="layout is 2 bits"):
        r1.check_layout(64)

    r2 = ControlRegister.model_validate({"name": "B", "selector": 1})
    r2.bind_location(Path.parse("isa/control_registers/B"), "b.yaml", Path.parse("isa"))
    r1_ok = ControlRegister.model_validate({"name": "A", "selector": 1})
    r1_ok.bind_location(Path.parse("isa/control_registers/A"), "a.yaml", Path.parse("isa"))
    with pytest.raises(LoadError, match="duplicate selector"):
        check_control_registers((r1_ok, r2), 64)
