"""llvm-project Bedrock target Generated directory management (`--llvm-project`, `--check`)."""

from __future__ import annotations

from collections.abc import Mapping
from pathlib import Path

# Where an llvm-project checkout keeps generated TableGen files of the Bedrock target.
GENERATED = Path("llvm/lib/Target/Bedrock/Generated")


def stale(files: Mapping[str, str], directory: Path) -> list[Path]:
    """Return sorted `.td` paths in `directory` differing from `files` (modified, missing, or extra)."""
    found = {path.name for path in directory.glob("*.td")} if directory.is_dir() else set()
    differing = [
        directory / name
        for name, text in files.items()
        if not (directory / name).is_file() or (directory / name).read_text(encoding="utf-8") != text
    ]
    return sorted([*differing, *(directory / name for name in found - files.keys())])


def write(files: Mapping[str, str], directory: Path) -> None:
    """Write all generated `.td` files into `directory`, removing stale `.td` files."""
    directory.mkdir(parents=True, exist_ok=True)
    for path in directory.glob("*.td"):
        if path.name not in files:
            path.unlink()
    for name, text in files.items():
        (directory / name).write_text(text, encoding="utf-8")
