from __future__ import annotations

from collections.abc import Iterable

import pytest
from conftest import CAbiTree, replace

from bedrock.c_abi.abi import CAbiSpec
from bedrock.c_abi.preservation import Preservation, PreservationRow
from bedrock.errors import LoadError
from bedrock.register import Register


def preservation(c_abi_spec: CAbiSpec) -> Preservation:
    found = c_abi_spec.registry.get("c/abi/PRESERVATION")
    assert isinstance(found, Preservation)
    return found


def row(c_abi_spec: CAbiSpec, state: str) -> PreservationRow:
    return next(row for row in preservation(c_abi_spec).rows if row.state == state)


def names(registers: Iterable[Register]) -> list[str]:
    return [register.name for register in registers]


def test_general_registers_volatile_is_the_rest(c_abi_spec: CAbiSpec) -> None:
    general = row(c_abi_spec, "General registers")
    assert names(general.volatile(c_abi_spec.registry)) == [f"R{n}" for n in range(8)]
    assert names(general.kept(c_abi_spec.registry)) == [f"R{n}" for n in range(8, 16)]


def test_group_row_holds_every_register_of_the_group(c_abi_spec: CAbiSpec) -> None:
    vector = row(c_abi_spec, "Vector registers")
    assert names(vector.members(c_abi_spec.registry)) == [f"V{n}" for n in range(32)]


def test_segment_rows(c_abi_spec: CAbiSpec) -> None:
    segment = row(c_abi_spec, "Segment registers")
    assert names(segment.kept(c_abi_spec.registry)) == ["CS", "DS", "SS", "XS", "GS0"]
    assert names(segment.volatile(c_abi_spec.registry)) == ["GS1", "GS2", "GS3", "GS4"]


def test_status_is_in_no_row(c_abi_spec: CAbiSpec) -> None:
    listed = {register.name for each in preservation(c_abi_spec).rows for register in each.members(c_abi_spec.registry)}
    assert "STATUS" not in listed


def test_register_that_does_not_exist(c_abi_tree: CAbiTree) -> None:
    root = c_abi_tree.root
    replace(root / "c/abi/preservation.yaml", "isa/registers/SEGMENT/GS0]", "isa/registers/SEGMENT/GS5]")
    with pytest.raises(LoadError, match="GS5"):
        c_abi_tree.load()


def test_preserved_register_outside_its_row(c_abi_tree: CAbiTree) -> None:
    root = c_abi_tree.root
    replace(
        root / "c/abi/preservation.yaml",
        "    preserved: [isa/registers/STATE/VSTATUS]",
        "    preserved: [isa/registers/STATE/FSTATUS]",
    )
    with pytest.raises(LoadError, match="FSTATUS is preserved but not in row"):
        c_abi_tree.load()


def test_register_in_two_rows(c_abi_tree: CAbiTree) -> None:
    root = c_abi_tree.root
    replace(
        root / "c/abi/preservation.yaml",
        "    registers: [isa/registers/STATE/FLAGS]",
        "    registers: [isa/registers/STATE/FLAGS, isa/registers/STATE/FSTATUS]",
    )
    with pytest.raises(LoadError, match="FSTATUS is in two rows"):
        c_abi_tree.load()
