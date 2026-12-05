"""Unit tests for PageTable, descriptors, formats, walk levels, and PageTableLevelTable."""

from __future__ import annotations

from pathlib import Path as FsPath

import pytest

from bedrock.control_register import ControlRegister
from bedrock.declaration.error import LoadError
from bedrock.declaration.kind import Kind
from bedrock.declaration.path import Path
from bedrock.declaration.specification import Spec, load_file, resolve_references
from bedrock.page_table import PageTable, PagingFormat
from bedrock.page_table.field.index import IndexField
from bedrock.page_table.level import PageTableLevelTable
from bedrock.size import Size, load_size_declaration
from bedrock.value_table import Row, ValueTable

SPEC_ROOT = FsPath(__file__).resolve().parents[3]


class _Spec(Spec):
    pass


def _load_real_page_table(spec: Spec) -> PageTable:
    assert load_size_declaration(spec, "isa", Path.parse("isa")) is not None
    ptcr = load_file(
        spec,
        Kind(model=ControlRegister, file="control_register.yaml", path_segment=""),
        "isa/control_registers/ptcr",
        Path.parse("isa/control_registers"),
    )
    assert ptcr is not None
    ptcr.register_fields(spec)
    tt = load_file(
        spec, Kind(model=ValueTable[Row], file="tt.yaml", path_segment=""), "isa/control_registers/ptcr", ptcr.path
    )
    assert tt is not None
    tt.register_rows(spec)

    pt = load_file(
        spec, Kind(model=PageTable, file="page_table.yaml", path_segment=""), "isa/page_table", Path.parse("isa")
    )
    assert pt is not None
    pt.register_members(spec)

    for vt in pt.value_tables:
        table = load_file(
            spec, Kind(model=ValueTable[Row], file=f"{vt}.yaml", path_segment=""), "isa/page_table", pt.path
        )
        assert table is not None
        table.register_rows(spec)

    resolve_references(spec)
    return pt


def test_load_real_page_table_walk_levels_and_level_table() -> None:
    spec = _Spec(SPEC_ROOT, Path.parse("isa"))
    pt = _load_real_page_table(spec)
    word_bits = spec.require(Path.parse("isa/SIZE#Q"), Size).bits
    pt.check(spec, address_bits=word_bits, descriptor_bits=word_bits)
    assert pt.descriptor_bytes == 8

    la45 = spec.require(Path.parse("isa/PAGE_TABLE#LA45"), PagingFormat)
    la56 = spec.require(Path.parse("isa/PAGE_TABLE#LA56"), PagingFormat)
    assert pt.sign_bit(la45) == 44
    assert pt.sign_bit(la56) == 55

    levels_45 = pt.levels(la45)
    assert [lvl.name for lvl in levels_45] == ["L3", "L2", "L1"]
    assert [(lvl.table_bytes, lvl.leaf_bytes) for lvl in levels_45] == [
        (16384, 1 << 34),
        (16384, 1 << 23),
        (4096, 1 << 14),
    ]
    assert len(pt.levels(la56)) == 4

    assert isinstance(spec.get(Path.parse("isa/PAGE_TABLE#LEAF.PFN")), object)
    assert isinstance(spec.get(Path.parse("isa/PAGE_TABLE#TABLE.NEXT_TABLE")), object)

    lvl_table = PageTableLevelTable.model_validate(
        {
            "name": "PT_LEVEL",
            "rows": [
                {"value": 1, "name": "L1", "level": "isa/PAGE_TABLE#L1"},
                {"value": 2, "name": "L2", "level": "isa/PAGE_TABLE#L2"},
            ],
        }
    )
    lvl_table.bind_location(Path.parse("isa/PT_LEVEL"), "pt.yaml", Path.parse("isa"))
    spec.register(lvl_table)
    lvl_table.register_rows(spec)
    resolve_references(spec)
    assert isinstance(lvl_table.rows[0].level.target, IndexField)


def test_page_table_validation_rejects_bad_order_and_selector_mismatch() -> None:
    spec = _Spec(SPEC_ROOT, Path.parse("isa"))
    pt = _load_real_page_table(spec)

    with pytest.raises(LoadError, match="linear address layout must cover 32"):
        pt.check(spec, address_bits=32, descriptor_bits=64)
    with pytest.raises(LoadError, match="descriptor layout is 64 bits"):
        pt.check(spec, address_bits=64, descriptor_bits=32)

    bad_order = PageTable.model_validate(
        {
            "identifier": "BAD_PT",
            "name": "bad page table",
            "root": "isa/control_registers/PTCR#ROOT_PAGE",
            "layout": "ssssaaaaoooo",
            "fields": {
                "s": {"name": "SIGN", "kind": "sign"},
                "a": {"name": "L1", "kind": "index"},
                "o": {"name": "OFF", "kind": "offset"},
            },
            "formats": {},
            "descriptors": {
                "LEAF": {
                    "name": "leaf",
                    "layout": "____FFTP",
                    "selector": {"field": "T", "value": 0},
                    "frame": "PFN",
                    "fields": {"F": {"name": "PFN"}, "T": {"name": "T"}, "P": {"name": "P"}},
                },
                "TABLE": {
                    "name": "table",
                    "layout": "____NNTP",
                    "selector": {"field": "T", "value": 1},
                    "next_table": "NEXT",
                    "fields": {"N": {"name": "NEXT"}, "T": {"name": "T"}, "P": {"name": "P"}},
                },
            },
        }
    )
    bad_order.bind_location(Path.parse("isa/BAD_PT"), "bad.yaml", Path.parse("isa"))
    with pytest.raises(LoadError, match="frame starts at bit 2"):
        bad_order.check(spec, address_bits=12, descriptor_bits=8)
