"""The entry point rules (elf-abi/program-loading, U-159)."""

from __future__ import annotations

from collections.abc import Callable

import pytest

from bedrock.declaration.error import LoadError
from bedrock.declaration.path import Path
from bedrock.elf.entry.point import EntryImage, EntryKind, EntryPointRules
from bedrock.elf.specification import ElfAbi


def test_kind_of_each_file_type(elf: ElfAbi) -> None:
    rules = elf.require(Path.parse("elf/ENTRY_POINT"), EntryPointRules)
    found = {(rule.type, rule.image): rule.kind for rule in rules.rules}
    assert found == {
        ("ET_REL", EntryImage.ANY): EntryKind.ZERO,
        ("ET_EXEC", EntryImage.ANY): EntryKind.ABSOLUTE,
        ("ET_DYN", EntryImage.EXECUTABLE): EntryKind.LOAD_BIAS_RELATIVE,
        ("ET_DYN", EntryImage.SHARED_OBJECT): EntryKind.ZERO,
    }


def test_et_dyn_rule_without_its_image(changed: Callable[..., ElfAbi]) -> None:
    with pytest.raises(LoadError, match="ET_DYN rule names its image"):
        changed(
            ("elf/entry_point.yaml", "{type: ET_DYN, image: shared_object, kind: zero}", "{type: ET_DYN, kind: zero}")
        )
