"""Shared test trees. The tests read a copy of the spec in which every instruction member directory is a member: one
that its listing does not name (U-120) is registered with temporary encodings (unlisted_instructions). A tree copies
that copy but keeps only the instructions and extensions a test names.
"""

from __future__ import annotations

import fcntl
import os
import re
import shutil
import subprocess
import sys
import textwrap
from collections.abc import Callable, Iterable
from functools import cache
from pathlib import Path
from tempfile import TemporaryDirectory
from typing import Protocol, TextIO

import pytest
from unlisted_instructions import register_unlisted

from bedrock.c_abi.abi import CAbiSpec, load_c_abi
from bedrock.elf.abi import ElfSpec, load_elf
from bedrock.isa import IsaSpec, load_isa
from bedrock.loader.listing import read_listing
from bedrock.statement.assemble import Assembler

SPEC = Path(__file__).resolve().parents[2]
# The directories of the specifications, each loaded on top of the ones before it.
LAYERS = ("isa", "elf", "c/abi")


_SUITE_LOCK = pytest.StashKey[TextIO]()


def pytest_configure(config: pytest.Config) -> None:
    """A run of the whole suite (pytest without paths) waits until no other run of the whole suite in this repository
    or its worktrees is running.
    """
    if hasattr(config, "workerinput") or config.args_source is not pytest.Config.ArgsSource.TESTPATHS:
        return
    common = subprocess.run(
        ["git", "rev-parse", "--git-common-dir"], cwd=SPEC, capture_output=True, text=True, check=True
    ).stdout.strip()
    lock = (SPEC / common / "bedrock-spec-tests.lock").open("w")
    try:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except BlockingIOError:
        print(
            f"Another run of the whole suite holds {lock.name}; waiting for it to finish.", file=sys.stderr, flush=True
        )
        fcntl.flock(lock, fcntl.LOCK_EX)
    config.stash[_SUITE_LOCK] = lock


def pytest_unconfigure(config: pytest.Config) -> None:
    lock = config.stash.get(_SUITE_LOCK, None)
    if lock is not None:
        lock.close()


@pytest.fixture(scope="session")
def spec_root(tmp_path_factory: pytest.TempPathFactory) -> Path:
    """The run's read-only copy of the spec with its unlisted instructions registered, made once per test run."""

    def copy(directory: Path) -> None:
        _copy_spec(directory)
        register_unlisted(directory)
        for layer in LAYERS:
            _read_only(directory / layer)

    return once(tmp_path_factory, "spec", copy)


@pytest.fixture(scope="session")
def spec(spec_root: Path) -> IsaSpec:
    """The spec of spec_root, loaded once. Tests only read it."""
    return load_isa(spec_root)


@pytest.fixture(scope="session")
def elf_spec(spec_root: Path, spec: IsaSpec) -> ElfSpec:
    """The ELF ABI of spec_root over spec, loaded once. Tests only read it."""
    return load_elf(spec_root, spec)


@pytest.fixture(scope="session")
def c_abi_spec(spec_root: Path, elf_spec: ElfSpec) -> CAbiSpec:
    """The C ABI of spec_root over elf_spec, loaded once. Tests only read it."""
    return load_c_abi(spec_root, elf_spec)


@pytest.fixture(scope="session")
def assembler(spec: IsaSpec) -> Assembler:
    """An assembler of the instructions of spec."""
    return Assembler(spec.registry)


# The environment variable that names the llvm-project build of a test with the llvm marker.
LLVM_BUILD = "BEDROCK_LLVM_BUILD"


@pytest.fixture(scope="session")
def llvm_build() -> Path:
    """The llvm-project build directory that BEDROCK_LLVM_BUILD names; a test that needs it fails without it."""
    value = os.environ.get(LLVM_BUILD)
    if not value:
        pytest.fail(f"{LLVM_BUILD} names no llvm-project build directory")
    build = Path(value)
    if not (build / "bin/llvm-mc").is_file():
        pytest.fail(f"{build} has no bin/llvm-mc")
    return build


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


def _kept(listing: Path, source: Path, keep: Iterable[str]) -> None:
    """Writes into listing the members of the listing source that keep names."""
    names = read_listing(source.parent, source.name)
    listing.write_text("".join(f"- {name}\n" for name in names if name in keep))


_INSTRUCTION_REF = re.compile(r"\\BedrockRef(?:\[[^\]]*\])?\{isa/(?:extensions/[^/{}]+/)?instructions/([A-Za-z0-9]+)\}")


@cache
def _referenced_by(name: str) -> frozenset[str]:
    """The instruction members that the prose of the instruction member name names."""
    return frozenset(
        found.lower()
        for prose in (SPEC / "isa").glob(f"**/instructions/{name}/*.tex")
        for found in _INSTRUCTION_REF.findall(prose.read_text())
    )


_DECLARED_INSTRUCTION = re.compile(r"\bisa/(?:extensions/[^/\s,\]]+/)?instructions/([A-Za-z0-9]+)\b")


@cache
def _declared() -> frozenset[str]:
    """The instruction members that a declaration other than an instruction names (the CFI landing instructions)."""
    return frozenset(
        found.lower()
        for declaration in (SPEC / "isa").glob("**/*.yaml")
        if "instructions" not in declaration.relative_to(SPEC / "isa").parts and "engine" not in declaration.parts
        for found in _DECLARED_INSTRUCTION.findall(declaration.read_text())
    )


def _with_referenced(keep: set[str]) -> set[str]:
    """keep, every instruction member that another declaration names, and every instruction member that the prose of
    a kept member names, so the references of the declarations and of the prose of a kept instruction resolve.
    """
    keep |= _declared()
    pending = list(keep)
    while pending:
        for found in _referenced_by(pending.pop()) - keep:
            keep.add(found)
            pending.append(found)
    return keep


def _link_spec(root: Path, source: Path, instructions: Iterable[str], extensions: Iterable[str] | None) -> None:
    """Makes root/isa a tree of links into source, an isa directory of the spec. instructions names the instruction
    member directories kept in every unit, beside the files of each instructions directory; extensions names the
    extension directories kept (None keeps all of them). Each listing of kept members is a file of the tree's own.
    """
    keep = _with_referenced(set(instructions))
    kept_extensions = None if extensions is None else set(extensions)

    def members(target: Path, source: Path) -> None:
        target.mkdir()
        for entry in source.iterdir():
            if entry.name == "instruction.yaml":
                _kept(target / entry.name, entry, keep)
            elif not entry.is_dir() or entry.name in keep:
                (target / entry.name).symlink_to(entry)

    def unit(target: Path, source: Path, skipped: tuple[str, ...] = ()) -> None:
        target.mkdir(parents=True)
        for entry in source.iterdir():
            if entry.name == "instructions":
                members(target / entry.name, entry)
            elif entry.name not in skipped:
                (target / entry.name).symlink_to(entry)

    unit(root / "isa", source, ("engine", "__pycache__", "extensions"))
    (root / "isa/extensions").mkdir()
    for entry in (source / "extensions").iterdir():
        if entry.name == "extension.yaml" and kept_extensions is not None:
            _kept(root / "isa/extensions" / entry.name, entry, kept_extensions)
        elif not entry.is_dir():
            (root / "isa/extensions" / entry.name).symlink_to(entry)
        elif kept_extensions is None or entry.name in kept_extensions:
            unit(root / "isa/extensions" / entry.name, entry)


def _copy_spec(root: Path) -> None:
    """Copies the directory of each specification into root, without its engine and Python caches."""
    for layer in LAYERS:

        def ignore(directory: str, names: list[str], top: Path = SPEC / layer) -> set[str]:
            return (
                {"engine", "__pycache__"}
                if Path(directory) == top
                else shutil.ignore_patterns("__pycache__")(directory, names)
            )

        shutil.copytree(SPEC / layer, root / layer, ignore=ignore)


class Tree:
    """A copy in root, which a test changes, of source, the isa directory of a spec (see _link_spec for instructions
    and extensions).
    """

    def __init__(
        self,
        root: Path,
        source: Path,
        instructions: Iterable[str] = (),
        extensions: Iterable[str] | None = None,
    ) -> None:
        self.root = root
        with TemporaryDirectory() as links:
            _link_spec(Path(links), source, instructions, extensions)
            shutil.copytree(Path(links, "isa"), root / "isa", ignore=shutil.ignore_patterns("__pycache__"))
        _writable(root / "isa")

    def load(self) -> IsaSpec:
        return load_isa(self.root)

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


def _read_only(directory: Path) -> None:
    """Takes the write permission from every file and directory under directory, leaving the targets of links alone."""
    for here, _, files in os.walk(directory):
        for name in [*files, "."]:
            path = Path(here, name)
            if not path.is_symlink():
                path.chmod(path.stat().st_mode & ~0o222)


def _writable(directory: Path) -> None:
    """Gives the owner write permission on directory and everything under it, which a copy of a read-only tree
    lacks.
    """
    for here, _, files in os.walk(directory):
        for path in [Path(here), *(Path(here, name) for name in files)]:
            path.chmod(path.stat().st_mode | 0o200)


class MakeTree(Protocol):
    """Makes the test's Tree, keeping the instructions and extensions it names."""

    def __call__(self, instructions: Iterable[str] = (), extensions: Iterable[str] | None = None) -> Tree: ...


@pytest.fixture
def make_tree(tmp_path: Path, spec_root: Path) -> MakeTree:
    def make(instructions: Iterable[str] = (), extensions: Iterable[str] | None = None) -> Tree:
        return Tree(tmp_path, spec_root / "isa", instructions, extensions)

    return make


def replace(file: Path, old: str, new: str) -> None:
    """file with its one occurrence of old replaced by new."""
    text = file.read_text()
    if text.count(old) != 1:
        raise AssertionError(f"{file}: {old!r} occurs {text.count(old)} times")
    file.write_text(text.replace(old, new))


def _layer_tree(root: Path, source: Path, layer: str) -> None:
    """root with the layers below layer linked to source, the run's copy of the spec, and layer copied to change."""
    for below in LAYERS[: LAYERS.index(layer)]:
        (root / below).parent.mkdir(parents=True, exist_ok=True)
        (root / below).symlink_to(source / below)
    shutil.copytree(source / layer, root / layer)
    _writable(root / layer)


class ElfTree:
    """A copy in root, which a test changes, of the run's elf directory, loaded over the run's ISA."""

    def __init__(self, root: Path, source: Path, isa: IsaSpec) -> None:
        _layer_tree(root, source, "elf")
        self.root = root
        self._isa = isa

    def load(self) -> ElfSpec:
        return load_elf(self.root, self._isa)


class CAbiTree:
    """A copy in root, which a test changes, of the run's c/abi directory, loaded over the run's ELF ABI."""

    def __init__(self, root: Path, source: Path, elf: ElfSpec) -> None:
        _layer_tree(root, source, "c/abi")
        self.root = root
        self._elf = elf

    def load(self) -> CAbiSpec:
        return load_c_abi(self.root, self._elf)


@pytest.fixture
def elf_tree(tmp_path: Path, spec_root: Path, spec: IsaSpec) -> ElfTree:
    return ElfTree(tmp_path / "tree", spec_root, spec)


@pytest.fixture
def c_abi_tree(tmp_path: Path, spec_root: Path, elf_spec: ElfSpec) -> CAbiTree:
    return CAbiTree(tmp_path / "tree", spec_root, elf_spec)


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
