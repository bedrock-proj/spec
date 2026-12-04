"""FMOVCR's constant table. Expected values come from the FMOVCR entry, manual 4 (default NaNs, S results) and the
IEEE-754 binary32 and binary64 formats.
"""

from __future__ import annotations

import pytest
from conftest import MakeTree, Tree

from bedrock.errors import LoadError
from bedrock.isa import IsaSpec

FMOVCR = "isa/extensions/fp/instructions/fmovcr"
TABLE = "isa/extensions/FP/instructions/FMOVCR/CONSTANT"


def test_constants_have_both_formats(spec: IsaSpec) -> None:
    table = spec.registry.get(TABLE)
    rows = {row.name: row for row in table.rows}
    assert len(rows) == 40 and type(table).__name__ == "FloatConstantTable"
    assert (rows["PI"].value, rows["PI"].s, rows["PI"].d) == (0x10, 0x40490FDB, 0x400921FB54442D18)
    assert rows["SQRT1_2"].d == 0x3FE6A09E667F3BCD
    assert [rows[name].value for name in ("E", "LOG10_2", "INF", "MAX", "NEG_MAX_SUBNORMAL")] == [
        0x18,
        0x1E,
        0x20,
        0x26,
        0x2E,
    ]
    assert (rows["QNAN"].s, rows["QNAN"].d) == (0x7FC00000, 0x7FF8000000000000)
    assert (rows["MAX"].s, rows["MAX"].d) == (0x7F7FFFFF, 0x7FEFFFFFFFFFFFFF)
    assert (rows["EPSILON"].s, rows["EPSILON"].d) == (0x34000000, 0x3CB0000000000000)


def test_fmovcr_selects_a_listed_constant(spec: IsaSpec) -> None:
    fmovcr = spec.registry.get("isa/extensions/FP/instructions/FMOVCR")
    assert [table.path for table in fmovcr.tables] == [TABLE]
    operand = next(iter(fmovcr.forms)).payload.label("fconst_id")
    names = operand.allowed_names(fmovcr.path)
    assert len(names) == 40 and names[:2] == ["ZERO", "NEG_ZERO"]


def test_a_listed_table_file_exists(make_tree: MakeTree) -> None:
    tree: Tree = make_tree(["fmovcr"])
    tree.replace(f"{FMOVCR}/instruction.yaml", "operand_tables: [constant]", "operand_tables: [constants]")
    with pytest.raises(LoadError, match="names constants, which does not exist"):
        tree.load()


def test_a_table_kind_is_one_the_unit_sees(make_tree: MakeTree) -> None:
    tree: Tree = make_tree(["fmovcr"])
    tree.replace(f"{FMOVCR}/constant.yaml", "kind: float_constant", "kind: other")
    with pytest.raises(LoadError, match="instruction table kind 'other' is not one of float_constant"):
        tree.load()


def test_only_the_owner_selects_its_table(make_tree: MakeTree) -> None:
    tree: Tree = make_tree(["fmovcr"])
    tree.instruction(
        "other",
        f"""\
        description: test
        privilege: unprivileged
        flags: {{write: {{Z: unchanged, N: unchanged, C: unchanged, V: unchanged}}}}
        fflags: {{write: {{NV: unchanged, DZ: unchanged, OF: unchanged, UF: unchanged, NX: unchanged}}}}
        forms:
          - opcode_space: isa/OPCODE_SPACE#MEDIUM
            variants:
              - {{encoding: "11101100100z01dddd", bits: {{id: 8}}}}
            fields:
              z: {{name: size, kind: size, table: isa/extensions/FP/SIZE#SIZE_SD}}
              d: {{name: dst, kind: register, group: isa/extensions/FP/registers/FLOAT, width: size}}
            payload:
              id: {{kind: table, table: {TABLE}}}
            syntax_order: [id, dst]
        """,
        unit="isa/extensions/fp",
    )
    with pytest.raises(LoadError, match="a table of isa/extensions/FP/instructions/FMOVCR"):
        tree.load()
