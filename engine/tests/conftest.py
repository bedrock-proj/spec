"""Shared test trees. A tree copies the real spec but keeps only the instructions and extensions a test names."""

from __future__ import annotations

import shutil
import textwrap
from collections.abc import Iterable
from pathlib import Path
from typing import Any

import pytest

from bedrock.isa import IsaSpec, load_isa

SPEC = Path(__file__).resolve().parents[2]


@pytest.fixture(scope="session")
def spec() -> IsaSpec:
    """The real spec, loaded once. Tests only read it."""
    return load_isa(SPEC)


def _kept(listing: Path, keep: Iterable[str]) -> None:
    names = [line[2:] for line in listing.read_text().splitlines() if line.startswith("- ")]
    listing.write_text("".join(f"- {name}\n" for name in names if name in keep))


class Tree:
    """A copy of the spec in root.

    instructions names the instruction member directories kept in every unit; extensions names the extension
    directories kept (None keeps all of them).
    """

    def __init__(self, root: Path, instructions: Iterable[str] = (), extensions: Iterable[str] | None = None) -> None:
        self.root = root
        keep = set(instructions)
        kept_extensions = None if extensions is None else set(extensions)

        def ignore(directory: str, names: list[str]) -> list[str]:
            here = Path(directory)
            if here == SPEC / "isa":
                return ["engine", "__pycache__"]
            if here.name == "instructions" and (
                here.parent == SPEC / "isa" or here.parent.parent == SPEC / "isa/extensions"
            ):
                return [name for name in names if name != "instruction.yaml" and name not in keep]
            if here == SPEC / "isa/extensions" and kept_extensions is not None:
                return [name for name in names if name != "extension.yaml" and name not in kept_extensions]
            return [name for name in names if name == "__pycache__"]

        shutil.copytree(SPEC / "isa", root / "isa", ignore=ignore)
        for listing in [
            root / "isa/instructions/instruction.yaml",
            *root.glob("isa/extensions/*/instructions/instruction.yaml"),
        ]:
            _kept(listing, keep)
        if kept_extensions is not None:
            _kept(root / "isa/extensions/extension.yaml", kept_extensions)

    def write(self, relative: str, body: str) -> None:
        path = self.root / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(textwrap.dedent(body))

    def replace(self, relative: str, old: str, new: str, count: int = -1) -> None:
        path = self.root / relative
        text = path.read_text()
        assert old in text, f"{old!r} is not in {relative}"
        path.write_text(text.replace(old, new, count))

    def append(self, listing: str, member: str) -> None:
        """Add a member to a listing file."""
        path = self.root / listing
        text = path.read_text() if path.exists() else ""
        path.write_text(text + f"- {member}\n")

    def instruction(self, name: str, body: str, unit: str = "isa") -> None:
        """A new base (or unit) instruction member named name, listed last."""
        body = f"name: {name.upper()}\ntitle: test\n" + textwrap.dedent(body)
        self.write(f"{unit}/instructions/{name}/instruction.yaml", body)
        self.append(f"{unit}/instructions/instruction.yaml", name)

    def load(self) -> Any:
        return load_isa(self.root)


@pytest.fixture
def make_tree(tmp_path: Path) -> Any:
    def make(instructions: Iterable[str] = (), extensions: Iterable[str] | None = None) -> Tree:
        return Tree(tmp_path, instructions, extensions)

    return make
