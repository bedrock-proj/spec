from collections import Counter

import pytest

from bedrock.declaration.main import load
from bedrock.elf.declaration.specification import SpecificationDeclaration
from tests.specification import ELF, files_read


def test_reads_the_elf_abi() -> None:
    elf = load(SpecificationDeclaration, ELF)
    assert len(elf.relocations.items) == 69
    assert list(elf.code_models.items) == ["low", "small", "medium", "high", "large"]


def test_reads_every_elf_abi_file(monkeypatch: pytest.MonkeyPatch) -> None:
    paths = files_read(monkeypatch, SpecificationDeclaration, ELF)
    engine = ELF / "engine"
    assert paths == Counter(path for path in ELF.rglob("*.yaml") if engine not in path.parents)
