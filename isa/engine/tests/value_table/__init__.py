"""Unit tests for `ValueTable`, `ConditionCodeTable`, and `MemoryOrderTable`."""

from __future__ import annotations

from pathlib import Path as FsPath

import pytest
from pydantic import ValidationError

from bedrock.declaration.kind import Kind
from bedrock.declaration.path import Path
from bedrock.declaration.specification import Spec, load_file
from bedrock.value_table import Row, ValueTable
from bedrock.value_table.condition_code import ConditionCodeTable
from bedrock.value_table.memory_order import MemoryOrderTable

SPEC_ROOT = FsPath(__file__).resolve().parents[4]


class _IsaDummySpec(Spec):
    pass


def test_load_real_value_tables_from_isa_declarations() -> None:
    spec = _IsaDummySpec(SPEC_ROOT, Path.parse("isa"))
    cc = load_file(spec, Kind(model=ConditionCodeTable, file="condition_code.yaml"), "isa", Path.parse("isa"))
    mo = load_file(spec, Kind(model=MemoryOrderTable, file="memory_order.yaml"), "isa", Path.parse("isa"))
    tt = load_file(
        spec,
        Kind(model=ValueTable[Row], file="tt.yaml", path_segment=""),
        "isa/control_registers/ptcr",
        Path.parse("isa/control_registers/PTCR"),
    )

    assert cc is not None
    assert mo is not None
    assert tt is not None
    assert cc.width == 4
    assert not cc.is_architectural_name
    assert cc.values["EQ"] == 2
    assert cc.values["Z"] == 2
    eq_row = cc.by_name("Z")
    assert eq_row is not None and eq_row.identity == "EQ"

    assert mo.width == 3
    seqcst = mo.by_value(4)
    assert seqcst is not None and seqcst.identity == "SEQCST"

    assert tt.is_architectural_name
    assert tt.width == 2
    tt.register_rows(spec)
    assert spec.require(Path.parse("isa/control_registers/PTCR/TT#LA56"), Row).value == 3


def test_value_table_rejects_duplicate_values_and_names() -> None:
    with pytest.raises(ValidationError):
        ValueTable[Row].model_validate(
            {
                "name": "DUP_VAL",
                "rows": [
                    {"name": "A", "value": 0},
                    {"name": "B", "value": 0},
                ],
            }
        )
    with pytest.raises(ValidationError):
        ConditionCodeTable.model_validate(
            {
                "name": "DUP_ALIAS",
                "rows": [
                    {"name": "EQ", "aliases": ["Z"], "value": 0},
                    {"name": "ZERO", "aliases": ["Z"], "value": 1},
                ],
            }
        )
