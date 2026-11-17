"""Loading state records. Expected values come from manual chapter 17 (Figures 17-1 through 17-9)."""

from __future__ import annotations

from typing import Any

import pytest
from conftest import Tree

from bedrock.errors import LoadError

FP = "isa/extensions/fp/state_records/user.yaml"


@pytest.fixture
def tree(make_tree: Any) -> Tree:
    return make_tree()


def offsets(record: Any, value: int = 0) -> tuple[dict[str, int], int]:
    placed, size = record.layout(value)
    return {unit.name: unit.offset for unit in placed}, size


def test_base_records_follow_sections_17_1_and_17_2(spec: Any) -> None:
    user, size = offsets(spec.registry.get("isa/state_records/USER"))
    assert size == 200 and (user["R15"], user["GS0"], user["FLAGS"], user["LPC"], user["LPA"]) == (
        0x78,
        0x80,
        0xB0,
        0xB8,
        0xC0,
    )
    supervisor = spec.registry.get("isa/state_records/SUPERVISOR")
    packed = spec.registry.get("isa/state_records/SUPERVISOR#SUPERVISOR_STATE")
    assert offsets(supervisor)[1] == 8 and packed.layout.run("D").lsb == 16 and packed.layout.run("S").msb == 15


def test_fp_record_follows_section_17_3(spec: Any) -> None:
    fp, size = offsets(spec.registry.get("isa/extensions/FP/state_records/USER"))
    assert size == 192 and (fp["FFLAGS"], fp["FSTATUS"], fp["PRESENCE"]) == (0x80, 0x88, 0x90)
    presence = spec.registry.get("isa/extensions/FP/state_records/USER#PRESENCE")
    assert (presence.layout.run("f").lsb, presence.layout.run("s").lsb) == (16, 17)


def test_vector_record_size_follows_section_17_4(spec: Any) -> None:
    record = spec.registry.get("isa/extensions/VECTOR/state_records/USER")
    for vlen in (128, 256, 512, 1024, 2048):
        b = vlen // 8
        vector, size = offsets(record, vlen)
        assert size == 0x40 + 64 * -(-34 * b // 64)
        assert (vector["V0"], vector["P0"], vector["P15"]) == (0x40, 0x40 + 32 * b, 0x40 + 32 * b + 15 * b // 8)
    status = spec.registry.get("isa/extensions/VECTOR/state_records/USER#STATUS")
    assert offsets(record, 128)[0]["STATUS"] == 8 and status.layout.run("S").lsb == 16


def test_cfi_record_follows_section_17_5(spec: Any) -> None:
    assert offsets(spec.registry.get("isa/extensions/CFI/state_records/SUPERVISOR")) == ({"LKL": 0, "LKH": 8}, 16)


def test_cpuid_reports_record_revisions(spec: Any) -> None:
    field = spec.registry.get("isa/extensions/FP/cpuid/indices/FEATURES#USER_RECORD_REVISION")
    assert field.revision_of.get() is spec.registry.get("isa/extensions/FP/state_records/USER")


def test_presence_field_has_a_bit_per_slot(tree: Tree) -> None:
    tree.replace(FP, "slots: {start: F0, end: F15}", "slots: {start: F0, end: F14}")
    with pytest.raises(LoadError, match="16 bits for 15 slot units"):
        tree.load()


def test_slot_has_one_presence_bit(tree: Tree) -> None:
    tree.replace(FP, "slots: {start: FFLAGS, end: FFLAGS}", "slots: {start: F15, end: F15}")
    with pytest.raises(LoadError, match="\\['F15'\\] already have a presence bit"):
        tree.load()


def test_value_field_is_as_wide_as_its_register(tree: Tree) -> None:
    tree.replace(
        "isa/state_records/supervisor.yaml", "state: isa/registers/HIDDEN/DFA", "state: isa/registers/STATE/FLAGS"
    )
    with pytest.raises(LoadError, match="1 bits; isa/registers/STATE/FLAGS uses 4"):
        tree.load()


def test_revision_fits_its_cpuid_field(tree: Tree) -> None:
    tree.replace(FP, "revision: 1", "revision: 256")
    with pytest.raises(LoadError, match="revision 256 of isa/extensions/FP/state_records/USER does not fit 8 bits"):
        tree.load()


def test_range_stays_in_one_group(tree: Tree) -> None:
    tree.replace("isa/state_records/user.yaml", "end: isa/registers/GENERAL/R15", "end: isa/registers/SPECIAL/SP")
    with pytest.raises(LoadError, match="does not follow isa/registers/GENERAL/R0"):
        tree.load()
