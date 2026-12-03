"""Shared test trees. The tests read a copy of the spec in which every instruction member directory is a member: one
that its listing does not name (U-120) is registered with temporary encodings (unlisted_instructions). A tree copies
that copy but keeps only the instructions and extensions a test names.
"""

from __future__ import annotations

import fcntl
import hashlib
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
from typing import TextIO

import pytest
from unlisted_instructions import register_unlisted

from bedrock.document.sail import SailReference, sail_reference
from bedrock.isa import IsaSpec, load_isa
from bedrock.loader.listing import read_listing
from bedrock.sail.model import write_model
from bedrock.statement.assemble import Assembler

SPEC = Path(__file__).resolve().parents[2]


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
        _read_only(directory / "isa")

    return once(tmp_path_factory, "spec", copy)


@pytest.fixture(scope="session")
def spec(spec_root: Path) -> IsaSpec:
    """The spec of spec_root, loaded once. Tests only read it."""
    return load_isa(spec_root)


@pytest.fixture(scope="session")
def assembler(spec: IsaSpec) -> Assembler:
    """An assembler of the instructions of spec."""
    return Assembler(spec.registry)


# The environment variable that names the llvm-project build of a test with the llvm marker.
LLVM_BUILD = "BEDROCK_LLVM_BUILD"
# The memory that one xdist worker of the llvm tests needs: the decode comparison keeps a Sail interpreter of the
# whole model, about 2.3 GB at its largest.
LLVM_WORKER_BYTES = 5 * 2**29


def pytest_xdist_auto_num_workers(config: pytest.Config) -> int | None:
    """With -n auto, a run that selects the llvm tests takes no more workers than the available memory holds; any
    other run takes the default of one worker per processor.
    """
    selection = config.getoption("markexpr") or ""
    if "llvm" not in selection or selection.strip() == "not llvm":
        return None
    meminfo = Path("/proc/meminfo")
    if not meminfo.is_file():
        return None
    available = re.search(r"^MemAvailable:\s+(\d+) kB$", meminfo.read_text(), re.MULTILINE)
    if available is None:
        return None
    return max(1, min(os.cpu_count() or 1, int(available[1]) * 1024 // LLVM_WORKER_BYTES))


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


def _with_referenced(keep: set[str]) -> set[str]:
    """keep and every instruction member that the prose of a kept member names, so the prose of a kept instruction
    resolves.
    """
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
    """Copies the isa directory of the spec into root, without its engine and Python caches."""

    def ignore(directory: str, names: list[str]) -> list[str]:
        return (
            ["engine", "__pycache__"]
            if Path(directory) == SPEC / "isa"
            else shutil.ignore_patterns("__pycache__")(directory, names)
        )

    shutil.copytree(SPEC / "isa", root / "isa", ignore=ignore)


class SpecTree:
    """A spec in root that tests read: its declarations, the value of a Sail scenario in its model, and its Sail
    reference. The Sail interpreter keeps the z3 results of its type checks in z3_memo and reuses them.
    """

    def __init__(self, root: Path, z3_memo: Path) -> None:
        self.root = root
        self.z3_memo = z3_memo

    def load(self) -> IsaSpec:
        return load_isa(self.root)

    def model_files(self, directory: Path) -> list[Path]:
        """Every file of the tree's Sail model in reading order. The files that the model generates go into
        directory.
        """
        return [self.root / file for file in write_model(self.load(), self.root, directory)]

    def evaluate(self, scenario: str, expression: str) -> str:
        """The value of expression, as the Sail interpreter prints it, in the Sail model of the tree with the Sail
        scenario read after it.
        """
        with TemporaryDirectory() as temporary:
            directory = Path(temporary)
            (directory / "scenario.sail").write_text(textwrap.dedent(scenario))
            files = [*map(str, self.model_files(directory)), str(directory / "scenario.sail")]
            result = subprocess.run(
                ["sail", "-i", "--memo-z3-path", str(self.z3_memo), *files],
                cwd=directory,
                input=f"{expression}\n:run\n",
                capture_output=True,
                text=True,
                check=False,
            )
        found = re.findall(r"Result = (.*)", re.sub(r"\x1b\[[0-9;]*[A-Za-z]", "", result.stdout))
        assert found, result.stdout + result.stderr
        return found[-1].strip()

    def reference(self) -> SailReference:
        """The Sail reference of the tree, as the document shows it."""
        with TemporaryDirectory() as directory:
            return sail_reference(self.load(), self.root, Path(directory))


class Tree(SpecTree):
    """A copy in root, which a test changes, of source, the isa directory of a spec (see _link_spec for instructions
    and extensions).
    """

    def __init__(
        self,
        root: Path,
        z3_memo: Path,
        source: Path,
        instructions: Iterable[str] = (),
        extensions: Iterable[str] | None = None,
    ) -> None:
        super().__init__(root, z3_memo)
        with TemporaryDirectory() as links:
            _link_spec(Path(links), source, instructions, extensions)
            shutil.copytree(Path(links, "isa"), root / "isa", ignore=shutil.ignore_patterns("__pycache__"))
        _writable(root / "isa")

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


class SharedTree(SpecTree):
    """A tree of links into the run's read-only copy of the spec, which every test of a run reads and none changes.
    Its Sail model was generated once, into files. Each worker loads it and makes its Sail reference once.
    """

    def __init__(self, root: Path, z3_memo: Path, files: list[Path]) -> None:
        super().__init__(root, z3_memo)
        self.files = files
        self._spec: IsaSpec | None = None
        self._reference: SailReference | None = None

    def load(self) -> IsaSpec:
        if self._spec is None:
            self._spec = super().load()
        return self._spec

    def model_files(self, directory: Path) -> list[Path]:
        return self.files

    def reference(self) -> SailReference:
        """Sail writes the z3 results of the reference into root, which the workers share, so one worker at a time
        makes it.
        """
        if self._reference is None:
            with (self.root.parent / ".reference.lock").open("w") as lock:
                fcntl.flock(lock, fcntl.LOCK_EX)
                self._reference = super().reference()
        return self._reference


def _read_only(directory: Path, directories: bool = True) -> None:
    """Takes the write permission from every file under directory, and from its directories when directories holds,
    leaving the targets of links alone. pytest cannot remove a read-only directory that holds links.
    """
    for here, _, files in os.walk(directory):
        for name in [*files, *(["."] if directories else [])]:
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


def _z3_memo(tmp_path_factory: pytest.TempPathFactory) -> Path:
    """The z3 results that every Sail type check of this process (an xdist worker) reuses: a file of its own in the
    directory that BEDROCK_Z3_MEMO_DIR names, which outlives the run, or else a file in its temporary directory.
    """
    directory = os.environ.get("BEDROCK_Z3_MEMO_DIR")
    if directory is None:
        return tmp_path_factory.getbasetemp() / "sail_smt_cache"
    Path(directory).mkdir(parents=True, exist_ok=True)
    return Path(directory) / f"{os.environ.get('PYTEST_XDIST_WORKER', 'main')}.cache"


@pytest.fixture
def make_tree(tmp_path: Path, tmp_path_factory: pytest.TempPathFactory, spec_root: Path) -> Callable[..., Tree]:
    def make(instructions: Iterable[str] = (), extensions: Iterable[str] | None = None) -> Tree:
        return Tree(tmp_path, _z3_memo(tmp_path_factory), spec_root / "isa", instructions, extensions)

    return make


@pytest.fixture(scope="session")
def shared_tree(tmp_path_factory: pytest.TempPathFactory, spec_root: Path) -> Callable[..., SharedTree]:
    """Makes the shared tree of the instructions and extensions (as make_tree takes them), once per test run."""
    trees: dict[tuple[tuple[str, ...], tuple[str, ...] | None], SharedTree] = {}
    z3_memo = _z3_memo(tmp_path_factory)
    spec_copy = spec_root / "isa"

    def make(instructions: Iterable[str] = (), extensions: Iterable[str] | None = None) -> SharedTree:
        key = (tuple(sorted(set(instructions))), None if extensions is None else tuple(sorted(set(extensions))))
        if key not in trees:

            def build(directory: Path) -> None:
                _link_spec(directory / "tree", spec_copy, *key)
                files = SpecTree(directory / "tree", z3_memo).model_files(directory / "model")
                (directory / "files").write_text("".join(f"{file}\n" for file in files))
                _read_only(directory / "tree/isa", directories=False)

            name = "tree-" + hashlib.sha256(repr(key).encode()).hexdigest()[:16]
            directory = once(tmp_path_factory, name, build)
            files = [Path(line) for line in (directory / "files").read_text().splitlines()]
            trees[key] = SharedTree(directory / "tree", z3_memo, files)
        return trees[key]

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
