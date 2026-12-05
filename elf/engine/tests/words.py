"""The sentences of the ELF ABI document and their slots (elf/words.yaml, Q14)."""

from __future__ import annotations

from collections.abc import Callable

import pytest

from bedrock.declaration.error import LoadError
from bedrock.elf.specification import ElfAbi

FILE = "elf/words.yaml"


def test_sentence_without_a_slot_of_its_table(changed: Callable[..., ElfAbi]) -> None:
    with pytest.raises(LoadError, match="has the slots bytes, align, each once"):
        changed((FILE, "are {align}-byte aligned.", "are aligned."))


def test_sentence_with_a_slot_that_its_table_does_not_fill(changed: Callable[..., ElfAbi]) -> None:
    with pytest.raises(LoadError, match="has the slots properties, each once"):
        changed((FILE, "bits of {properties}.", "bits of {properties} in {pr_data}."))


def test_slot_with_a_format(changed: Callable[..., ElfAbi]) -> None:
    with pytest.raises(LoadError, match="is not a slot name"):
        changed((FILE, "take {bytes} bytes", "take {bytes:x} bytes"))
