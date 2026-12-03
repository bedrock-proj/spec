from __future__ import annotations

from pathlib import Path

import pytest
from elf_tree import SPEC, elf_tree, replace

from bedrock.elf.abi import load_elf
from bedrock.elf.loading import EntryImage, EntryKind, EntryPointRules, SegmentPermissions
from bedrock.errors import LoadError


def test_declared_rules() -> None:
    spec = load_elf(SPEC)
    rules = spec.registry.get("elf/ENTRY_POINT")
    assert isinstance(rules, EntryPointRules)
    found = {(rule.type, rule.image): rule.kind for rule in rules.rules}
    assert found["ET_DYN", EntryImage.EXECUTABLE] is EntryKind.LOAD_BIAS_RELATIVE
    permissions = spec.registry.get("elf/SEGMENT_PERMISSIONS")
    assert isinstance(permissions, SegmentPermissions)
    assert {mapping.am.get().name for mapping in permissions.mappings} == {"R", "RW", "RX", "X"}


def test_execute_only_segment_selects_the_execute_access_value() -> None:
    spec = load_elf(SPEC)
    permissions = spec.registry.get("elf/SEGMENT_PERMISSIONS")
    assert isinstance(permissions, SegmentPermissions)
    (mapping,) = [mapping for mapping in permissions.mappings if mapping.flags == ["PF_X"]]
    assert mapping.am.get() is spec.registry.get("isa/PAGE_TABLE/AM#X")


def test_meaning_of_each_kind() -> None:
    rules = load_elf(SPEC).registry.get("elf/ENTRY_POINT")
    assert isinstance(rules, EntryPointRules)
    meaning = rules.kinds[EntryKind.LOAD_BIAS_RELATIVE].description
    assert meaning == "pre-segment virtual address relative to the load base"


def test_kind_without_its_meaning(tmp_path: Path) -> None:
    root = elf_tree(tmp_path)
    replace(root / "elf/entry_point.yaml", '  absolute: {description: "absolute pre-segment virtual address"}\n', "")
    with pytest.raises(LoadError, match="kinds gives the meaning of each kind"):
        load_elf(root)


def test_et_dyn_rule_without_its_image(tmp_path: Path) -> None:
    root = elf_tree(tmp_path)
    replace(
        root / "elf/entry_point.yaml", "{type: ET_DYN, image: shared_object, kind: zero}", "{type: ET_DYN, kind: zero}"
    )
    with pytest.raises(LoadError, match="ET_DYN rule names its image"):
        load_elf(root)


def test_access_value_that_the_page_table_lacks(tmp_path: Path) -> None:
    root = elf_tree(tmp_path)
    replace(root / "elf/segment_permissions.yaml", "am: isa/PAGE_TABLE/AM#RX", "am: isa/PAGE_TABLE/AM#RWX")
    with pytest.raises(LoadError, match="AM#RWX: no declaration"):
        load_elf(root)


def test_fields_of_two_descriptors(tmp_path: Path) -> None:
    root = elf_tree(tmp_path)
    replace(
        root / "elf/segment_permissions.yaml",
        "am: isa/PAGE_TABLE/AM#R, set: [isa/PAGE_TABLE#LEAF.P,",
        "am: isa/PAGE_TABLE/AM#R, set: [isa/PAGE_TABLE#TABLE.P,",
    )
    with pytest.raises(LoadError, match="not of one descriptor"):
        load_elf(root)


def test_processor_section_flag_outside_the_processor_mask(tmp_path: Path) -> None:
    root = elf_tree(tmp_path)
    replace(root / "elf/section_flags.yaml", "value: 0x20000000", "value: 0x00100000")
    with pytest.raises(LoadError, match="SHF_MASKPROC"):
        load_elf(root)


def test_two_processor_section_flags_with_one_name(tmp_path: Path) -> None:
    root = elf_tree(tmp_path)
    replace(
        root / "elf/section_flags.yaml",
        "flags:\n",
        'flags:\n  - {name: SHF_BEDROCK_PURECODE, value: 0x10000000, description: "Another flag."}\n',
    )
    with pytest.raises(LoadError, match="SHF_BEDROCK_PURECODE has two entries"):
        load_elf(root)


def test_two_processor_section_flags_with_one_bit(tmp_path: Path) -> None:
    root = elf_tree(tmp_path)
    replace(
        root / "elf/section_flags.yaml",
        "flags:\n",
        'flags:\n  - {name: SHF_BEDROCK_OTHER, value: 0x30000000, description: "Another flag."}\n',
    )
    with pytest.raises(LoadError, match="share a bit"):
        load_elf(root)


def test_image_without_its_words(tmp_path: Path) -> None:
    root = elf_tree(tmp_path)
    replace(root / "elf/entry_point.yaml", '  any: {description: "any"}\n', "")
    with pytest.raises(LoadError, match="images gives the words of each image"):
        load_elf(root)
