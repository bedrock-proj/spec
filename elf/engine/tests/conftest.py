"""Shared ELF ABI test fixtures: the ELF ABI of the spec, and copies of elf/ that a test changes and loads over the ISA
of the spec.
"""

from __future__ import annotations

import shutil
from collections.abc import Callable
from pathlib import Path as FsPath

import pytest

from bedrock.elf.specification import ElfAbi, load_elf
from bedrock.specification import Isa, load_isa

SPEC_ROOT = FsPath(__file__).resolve().parents[3]


@pytest.fixture(scope="session")
def isa() -> Isa:
    """The ISA of the spec, loaded once. Tests only read it."""
    return load_isa(SPEC_ROOT)


@pytest.fixture(scope="session")
def elf(isa: Isa) -> ElfAbi:
    """The ELF ABI of the spec over isa, loaded once. Tests only read it."""
    return load_elf(SPEC_ROOT, isa)


@pytest.fixture
def changed(tmp_path: FsPath, isa: Isa) -> Callable[..., ElfAbi]:
    """Load a copy of elf/ in which each change (file, old, new) replaces the one occurrence of old in file and each
    removed file is gone, over isa.
    """

    def load(*changes: tuple[str, str, str], removed: tuple[str, ...] = ()) -> ElfAbi:
        root = tmp_path / "spec"
        shutil.copytree(SPEC_ROOT / "elf", root / "elf", ignore=shutil.ignore_patterns("engine"))
        for relative, old, new in changes:
            file = root / relative
            text = file.read_text(encoding="utf-8")
            assert text.count(old) == 1, f"{relative}: {old!r} occurs {text.count(old)} times"
            file.write_text(text.replace(old, new), encoding="utf-8")
        for relative in removed:
            (root / relative).unlink()
        return load_elf(root, isa)

    return load
