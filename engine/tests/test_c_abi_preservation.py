from __future__ import annotations

from collections.abc import Iterable
from pathlib import Path

import pytest
from c_abi_tree import SPEC, c_abi_tree
from elf_tree import replace

from bedrock.c_abi.abi import CAbiSpec, load_c_abi
from bedrock.c_abi.preservation import Preservation, PreservationRow
from bedrock.errors import LoadError
from bedrock.register import Register


@pytest.fixture(scope="module")
def spec() -> CAbiSpec:
    return load_c_abi(SPEC)


def preservation(spec: CAbiSpec) -> Preservation:
    found = spec.registry.get("c/abi/PRESERVATION")
    assert isinstance(found, Preservation)
    return found


def row(spec: CAbiSpec, state: str) -> PreservationRow:
    return next(row for row in preservation(spec).rows if row.state == state)


def names(registers: Iterable[Register]) -> list[str]:
    return [register.name for register in registers]


def test_general_registers_volatile_is_the_rest(spec: CAbiSpec) -> None:
    general = row(spec, "General registers")
    assert names(general.volatile(spec.registry)) == [f"R{n}" for n in range(8)]
    assert names(general.kept(spec.registry)) == [f"R{n}" for n in range(8, 16)]


def test_group_row_holds_every_register_of_the_group(spec: CAbiSpec) -> None:
    vector = row(spec, "Vector registers")
    assert names(vector.members(spec.registry)) == [f"V{n}" for n in range(32)]


def test_segment_rows(spec: CAbiSpec) -> None:
    segment = row(spec, "Segment registers")
    assert names(segment.kept(spec.registry)) == ["CS", "DS", "SS", "XS", "GS0"]
    assert names(segment.volatile(spec.registry)) == ["GS1", "GS2", "GS3", "GS4"]


def test_status_is_in_no_row(spec: CAbiSpec) -> None:
    listed = {register.name for each in preservation(spec).rows for register in each.members(spec.registry)}
    assert "STATUS" not in listed


def test_register_that_does_not_exist(tmp_path: Path) -> None:
    root = c_abi_tree(tmp_path)
    replace(root / "c/abi/preservation.yaml", "isa/registers/SEGMENT/GS0]", "isa/registers/SEGMENT/GS5]")
    with pytest.raises(LoadError, match="GS5"):
        load_c_abi(root)


def test_preserved_register_outside_its_row(tmp_path: Path) -> None:
    root = c_abi_tree(tmp_path)
    replace(
        root / "c/abi/preservation.yaml",
        "    preserved: [isa/registers/STATE/VSTATUS]",
        "    preserved: [isa/registers/STATE/FSTATUS]",
    )
    with pytest.raises(LoadError, match="FSTATUS is preserved but not in row"):
        load_c_abi(root)


def test_register_in_two_rows(tmp_path: Path) -> None:
    root = c_abi_tree(tmp_path)
    replace(
        root / "c/abi/preservation.yaml",
        "    registers: [isa/registers/STATE/FLAGS]",
        "    registers: [isa/registers/STATE/FLAGS, isa/registers/STATE/FSTATUS]",
    )
    with pytest.raises(LoadError, match="FSTATUS is in two rows"):
        load_c_abi(root)
