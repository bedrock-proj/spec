"""Shared test trees. A tree copies the real spec but keeps only the instructions and extensions a test names."""

from __future__ import annotations

import fcntl
import os
import re
import shutil
import subprocess
import textwrap
from collections.abc import Callable, Iterable
from pathlib import Path
from typing import Any

import pytest

from bedrock.isa import IsaSpec, load_isa
from bedrock.sail.model import write_model

SPEC = Path(__file__).resolve().parents[2]


@pytest.fixture(scope="session")
def spec() -> IsaSpec:
    """The real spec, loaded once. Tests only read it."""
    return load_isa(SPEC)


def once(tmp_path_factory: pytest.TempPathFactory, name: str, build: Callable[[Path], None]) -> Path:
    """The directory name that build fills, built once per test run: every xdist worker of the run gets the same
    directory.
    """
    base = tmp_path_factory.getbasetemp()
    directory = (base.parent if "PYTEST_XDIST_WORKER" in os.environ else base) / name
    directory.mkdir(parents=True, exist_ok=True)
    with (directory / ".lock").open("w") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        ready = directory / ".ready"
        if not ready.exists():
            build(directory)
            ready.touch()
    return directory


def _kept(listing: Path, keep: Iterable[str]) -> None:
    names = [line[2:] for line in listing.read_text().splitlines() if line.startswith("- ")]
    listing.write_text("".join(f"- {name}\n" for name in names if name in keep))


_INSTRUCTION_REF = re.compile(r"\\BedrockRef(?:\[[^\]]*\])?\{isa/(?:extensions/[^/{}]+/)?instructions/([A-Za-z0-9]+)\}")


def _with_referenced(keep: set[str]) -> set[str]:
    """keep and every instruction member that the prose of a kept member names, so the prose of a kept instruction
    resolves.
    """
    pending = list(keep)
    while pending:
        name = pending.pop()
        for prose in (SPEC / "isa").glob(f"**/instructions/{name}/*.tex"):
            for found in _INSTRUCTION_REF.findall(prose.read_text()):
                if found.lower() not in keep:
                    keep.add(found.lower())
                    pending.append(found.lower())
    return keep


class Tree:
    """A copy of the spec in root.

    instructions names the instruction member directories kept in every unit, beside the files of each instructions
    directory; extensions names the extension directories kept (None keeps all of them).
    """

    def __init__(self, root: Path, instructions: Iterable[str] = (), extensions: Iterable[str] | None = None) -> None:
        self.root = root
        keep = _with_referenced(set(instructions))
        kept_extensions = None if extensions is None else set(extensions)

        def ignore(directory: str, names: list[str]) -> list[str]:
            here = Path(directory)
            if here == SPEC / "isa":
                return ["engine", "__pycache__"]
            if here.name == "instructions" and (
                here.parent == SPEC / "isa" or here.parent.parent == SPEC / "isa/extensions"
            ):
                return [name for name in names if (here / name).is_dir() and name not in keep]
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
        """A new base (or unit) instruction member named name, listed last. A body without operands gives each operand
        that does not set the size a placeholder role, since only the tests of roles care about them.
        """
        body = f"name: {name.upper()}\ntitle: test\n" + with_placeholder_roles(textwrap.dedent(body))
        self.write(f"{unit}/instructions/{name}/instruction.yaml", body)
        self.append(f"{unit}/instructions/instruction.yaml", name)

    def load(self) -> Any:
        return load_isa(self.root)

    def evaluate(self, scenario: str, expression: str) -> str:
        """The value of expression, as the Sail interpreter prints it, in the Sail model of the tree with the Sail
        scenario read after it.
        """
        directory = self.root.parent / "sail"
        files = write_model(self.load(), self.root, directory)
        (directory / "scenario.sail").write_text(textwrap.dedent(scenario))
        result = subprocess.run(
            ["sail", "-i", *files, str(directory / "scenario.sail")],
            cwd=self.root,
            input=f"{expression}\n:run\n",
            capture_output=True,
            text=True,
            check=False,
        )
        found = re.findall(r"Result = (.*)", re.sub(r"\x1b\[[0-9;]*[A-Za-z]", "", result.stdout))
        assert found, result.stdout + result.stderr
        return found[-1].strip()


@pytest.fixture
def make_tree(tmp_path: Path) -> Any:
    def make(instructions: Iterable[str] = (), extensions: Iterable[str] | None = None) -> Tree:
        return Tree(tmp_path, instructions, extensions)

    return make


def with_placeholder_roles(body: str) -> str:
    """An instruction body that gives each operand of its forms that does not set the size the role 'Operand.', unless
    the body gives roles itself.
    """
    if "\noperands:" in "\n" + body:
        return body
    return body.replace("forms:\n", _placeholder_roles(body) + "forms:\n", 1)


def _placeholder_roles(body: str) -> str:
    """An operands entry giving each operand of the forms in body that does not set the size the role 'Operand.'."""
    from ruamel.yaml import YAML

    try:
        data = YAML(typ="safe").load(body)
    except Exception:
        return ""
    names: dict[str, None] = {}
    for form in (data or {}).get("forms") or []:
        for field in (form.get("fields") or {}).values():
            if isinstance(field, dict) and field.get("kind") != "size" and "name" in field:
                names[field["name"]] = None
        for place in ("payload", "fixed"):
            for key, operand in (form.get(place) or {}).items():
                if not (isinstance(operand, dict) and operand.get("kind") == "size"):
                    names[key] = None
    if not names:
        return ""
    return "operands:\n" + "".join(f"  {name}: 'Operand.'\n" for name in names)
