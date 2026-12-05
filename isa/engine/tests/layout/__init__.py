"""Unit tests for `Layout`, `LayoutMixin`, `Field`, and `Format`."""

from __future__ import annotations

from pathlib import Path as FsPath

import pytest
from pydantic import ValidationError

from bedrock.declaration.error import LoadError
from bedrock.declaration.kind import Kind
from bedrock.declaration.path import Path
from bedrock.declaration.specification import Spec, load_file, resolve_references
from bedrock.layout import Field
from bedrock.layout.format import Format
from bedrock.value_table import Row, ValueTable

SPEC_ROOT = FsPath(__file__).resolve().parents[4]


class _DummySpec(Spec):
    pass


def test_load_real_segment_and_fp_formats() -> None:
    spec = _DummySpec(SPEC_ROOT, Path.parse("isa"))
    segment = load_file(
        spec,
        Kind(model=Format, file="format.yaml", path_segment=""),
        "isa/registers/formats/segment",
        Path.parse("isa/registers/formats"),
    )
    fp_class = load_file(
        spec,
        Kind(model=Format, file="format.yaml", path_segment=""),
        "isa/extensions/fp/registers/formats/class_bitmap",
        Path.parse("isa/extensions/fp/registers/formats"),
    )

    assert segment is not None and segment.layout is not None
    assert segment.layout.width == 64
    assert not segment.is_architectural_name
    assert [f.name for _, f in segment.layout.labelled()] == ["BASE_PAGE", "E", "M", "B"]
    assert segment.layout.bits_of("B").width == 1
    assert segment.layout.bits_of("P").msb == 63
    segment.register_fields(spec)
    assert spec.require(Path.parse("isa/registers/formats/SEGMENT#E"), Field).width == 6

    assert fp_class is not None and fp_class.layout is not None
    assert fp_class.layout.width == 10


def test_layout_rejects_mismatched_letters_noncontiguous_runs_and_narrow_value_table(tmp_path: FsPath) -> None:
    with pytest.raises(ValidationError):
        Format.model_validate({"name": "MISSING", "layout": "AABB", "fields": {"A": {"name": "FA"}}})
    with pytest.raises(ValidationError):
        Format.model_validate({"name": "SPLIT", "layout": "ABBA", "fields": {"A": {"name": "FA"}, "B": {"name": "FB"}}})

    spec = _DummySpec(tmp_path, Path.parse("isa"))
    table = ValueTable[Row].model_validate(
        {
            "name": "MODES",
            "rows": [
                {"name": "M0", "value": 0},
                {"name": "M1", "value": 5},
            ],
        }
    )
    table.bind_location(Path.parse("isa/MODES"), "modes.yaml", Path.parse("isa"))
    spec.register(table)

    fmt = Format.model_validate(
        {
            "name": "NARROW",
            "layout": "MM",
            "fields": {"M": {"name": "MODE", "values": "isa/MODES"}},
        }
    )
    fmt.bind_location(Path.parse("isa/NARROW"), "narrow.yaml", Path.parse("isa"))
    spec.register(fmt)
    resolve_references(spec)

    assert fmt.layout is not None
    with pytest.raises(LoadError, match="is 2 bits; isa/MODES requires 3"):
        fmt.layout.check_value_tables()
