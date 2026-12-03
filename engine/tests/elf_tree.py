"""ELF ABI test trees: the ISA of the spec, and a copy of elf/ that a test changes."""

from __future__ import annotations

import shutil
from pathlib import Path

SPEC = Path(__file__).resolve().parents[2]


def elf_tree(root: Path) -> Path:
    """root with isa/ linked to the spec's ISA and elf/ copied, to change before loading."""
    root.mkdir(parents=True, exist_ok=True)
    (root / "isa").symlink_to(SPEC / "isa")
    shutil.copytree(SPEC / "elf", root / "elf", ignore=shutil.ignore_patterns("engine"))
    return root


def replace(file: Path, old: str, new: str) -> None:
    """file with its one occurrence of old replaced by new."""
    text = file.read_text()
    if text.count(old) != 1:
        raise AssertionError(f"{file}: {old!r} occurs {text.count(old)} times")
    file.write_text(text.replace(old, new))
