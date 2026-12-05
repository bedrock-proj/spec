"""The segment permission mapping (elf-abi/program-loading, U-160)."""

from __future__ import annotations

from collections.abc import Callable

import pytest

from bedrock.declaration.error import LoadError
from bedrock.declaration.path import Path
from bedrock.elf.segment_permissions import SegmentPermissions
from bedrock.elf.specification import ElfAbi


def test_flags_select_the_access_value(elf: ElfAbi) -> None:
    permissions = elf.require(Path.parse("elf/SEGMENT_PERMISSIONS"), SegmentPermissions)
    selected = {mapping.flags: mapping.am.target.name for mapping in permissions.mappings}
    assert selected == {("PF_R",): "R", ("PF_R", "PF_W"): "RW", ("PF_R", "PF_X"): "RX", ("PF_X",): "X"}
    assert {field.target.name for mapping in permissions.mappings for field in mapping.set} == {"P", "U"}


def test_access_value_that_the_page_table_lacks(changed: Callable[..., ElfAbi]) -> None:
    with pytest.raises(LoadError, match="unresolved reference isa/PAGE_TABLE/AM#RWX"):
        changed(("elf/segment_permissions.yaml", "am: isa/PAGE_TABLE/AM#RX", "am: isa/PAGE_TABLE/AM#RWX"))


def test_fields_of_two_descriptors(changed: Callable[..., ElfAbi]) -> None:
    with pytest.raises(LoadError, match="not of one descriptor"):
        changed(
            (
                "elf/segment_permissions.yaml",
                "am: isa/PAGE_TABLE/AM#R, set: [isa/PAGE_TABLE#LEAF.P,",
                "am: isa/PAGE_TABLE/AM#R, set: [isa/PAGE_TABLE#TABLE.P,",
            )
        )


def test_flags_twice(changed: Callable[..., ElfAbi]) -> None:
    with pytest.raises(LoadError, match="a combination of flags has one mapping"):
        changed(("elf/segment_permissions.yaml", "{flags: [PF_X]", "{flags: [PF_R]"))


def test_fields_of_a_register(changed: Callable[..., ElfAbi]) -> None:
    with pytest.raises(LoadError, match="not of one descriptor"):
        changed(
            (
                "elf/segment_permissions.yaml",
                "am: isa/PAGE_TABLE/AM#R, set: [isa/PAGE_TABLE#LEAF.P, isa/PAGE_TABLE#LEAF.U]",
                "am: isa/PAGE_TABLE/AM#R, set: [isa/registers/STATE/FLAGS#Z]",
            )
        )


def test_access_value_of_another_table(changed: Callable[..., ElfAbi]) -> None:
    with pytest.raises(LoadError, match="is not a value of a field of isa/PAGE_TABLE#LEAF"):
        changed(("elf/segment_permissions.yaml", "am: isa/PAGE_TABLE/AM#R,", "am: isa/CONDITION_CODE#EQ,"))
