"""The ELF header declaration (elf-abi/object-format, U-158)."""

from __future__ import annotations

from collections.abc import Callable

import pytest

from bedrock.declaration.error import LoadError
from bedrock.declaration.path import Path
from bedrock.elf.header import Header
from bedrock.elf.specification import ElfAbi


def test_header_values(elf: ElfAbi) -> None:
    header = elf.require(Path.parse("elf/HEADER"), Header)
    assert (header.machine.name, header.machine.value, header.flags) == ("EM_BEDROCK", 0xFFB0, 0)
    assert (header.sizes.e_ehsize, header.sizes.e_phentsize, header.sizes.e_shentsize) == (64, 56, 64)


def test_identification_values_in_gabi_order(elf: ElfAbi) -> None:
    values = elf.require(Path.parse("elf/HEADER"), Header).identification.values()
    assert [field for field, _ in values][4:7] == ["EI_CLASS", "EI_DATA", "EI_VERSION"]
    assert dict(values)["EI_CLASS"] == ("ELFCLASS64",)
    assert dict(values)["EI_OSABI"] == ("ELFOSABI_NONE", "ELFOSABI_GNU")


def test_constant_of_another_field(changed: Callable[..., ElfAbi]) -> None:
    with pytest.raises(LoadError, match="EI_CLASS"):
        changed(("elf/header.yaml", "EI_CLASS: ELFCLASS64", "EI_CLASS: ELFDATA2LSB"))


def test_gnu_os_abi_is_only_elfosabi_gnu(changed: Callable[..., ElfAbi]) -> None:
    with pytest.raises(LoadError, match="EI_OSABI"):
        changed(("elf/header.yaml", "gnu: ELFOSABI_GNU", "gnu: ELFOSABI_FREEBSD"))
