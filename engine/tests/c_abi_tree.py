"""C ABI test trees: the ISA and the ELF ABI of the spec, and a copy of c/abi/ that a test changes."""

from __future__ import annotations

import shutil
from pathlib import Path

SPEC = Path(__file__).resolve().parents[2]


def c_abi_tree(root: Path) -> Path:
    """root with isa/ and elf/ linked to the spec's and c/abi/ copied, to change before loading."""
    root.mkdir(parents=True, exist_ok=True)
    (root / "isa").symlink_to(SPEC / "isa")
    (root / "elf").symlink_to(SPEC / "elf")
    shutil.copytree(SPEC / "c/abi", root / "c/abi", ignore=shutil.ignore_patterns("engine"))
    return root
