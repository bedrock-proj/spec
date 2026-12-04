from __future__ import annotations

from pathlib import Path

import pytest
from conftest import ElfTree, replace

from bedrock.elf.abi import ElfSpec
from bedrock.elf.document import header as header_document
from bedrock.elf.document import renderer
from bedrock.elf.header import Header
from bedrock.errors import LoadError


def test_header_values(elf_spec: ElfSpec) -> None:
    header = elf_spec.registry.get("elf/HEADER")
    assert isinstance(header, Header)
    assert (header.machine.name, header.machine.value) == ("EM_BEDROCK", 0xFFB0)
    assert header.flags == 0
    assert header.identification.EI_CLASS == "ELFCLASS64"
    assert header.identification.EI_DATA == "ELFDATA2LSB"
    assert (header.identification.EI_OSABI.default, header.identification.EI_OSABI.gnu) == (
        "ELFOSABI_NONE",
        "ELFOSABI_GNU",
    )
    assert (header.sizes.e_ehsize, header.sizes.e_phentsize, header.sizes.e_shentsize) == (64, 56, 64)


def test_constant_of_another_field(elf_tree: ElfTree) -> None:
    root = elf_tree.root
    replace(root / "elf/header.yaml", "EI_CLASS: ELFCLASS64", "EI_CLASS: ELFDATA2LSB")
    with pytest.raises(LoadError, match="EI_CLASS"):
        elf_tree.load()


def test_gnu_os_abi_is_only_elfosabi_gnu(elf_tree: ElfTree) -> None:
    root = elf_tree.root
    replace(root / "elf/header.yaml", "gnu: ELFOSABI_GNU", "gnu: ELFOSABI_FREEBSD")
    with pytest.raises(LoadError, match="EI_OSABI"):
        elf_tree.load()


def test_identification_table_gives_both_os_abi_values(elf_spec: ElfSpec, spec_root: Path) -> None:
    spec = elf_spec
    header = spec.registry.get("elf/HEADER")
    assert isinstance(header, Header)
    table = header_document.identification(renderer(spec, spec_root), header)
    assert r"\texttt{EI\_OSABI} & \texttt{ELFOSABI\_NONE} or \texttt{ELFOSABI\_GNU}\\" in table
