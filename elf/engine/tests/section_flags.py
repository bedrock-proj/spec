"""The processor section flags (elf-abi/object-format)."""

from __future__ import annotations

from collections.abc import Callable

import pytest

from bedrock.declaration.error import LoadError
from bedrock.elf.specification import ElfAbi


def test_flag_outside_the_processor_mask(changed: Callable[..., ElfAbi]) -> None:
    with pytest.raises(LoadError, match="SHF_MASKPROC"):
        changed(("elf/section_flags.yaml", "value: 0x20000000", "value: 0x00100000"))


def test_two_flags_with_one_name(changed: Callable[..., ElfAbi]) -> None:
    other = 'flags:\n  - {name: SHF_BEDROCK_PURECODE, value: 0x10000000, description: "Another flag."}\n'
    with pytest.raises(LoadError, match="SHF_BEDROCK_PURECODE has two entries"):
        changed(("elf/section_flags.yaml", "flags:\n", other))


def test_two_flags_with_one_bit(changed: Callable[..., ElfAbi]) -> None:
    other = 'flags:\n  - {name: SHF_BEDROCK_OTHER, value: 0x30000000, description: "Another flag."}\n'
    with pytest.raises(LoadError, match="share a bit"):
        changed(("elf/section_flags.yaml", "flags:\n", other))
