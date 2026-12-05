"""Shared ISA test trees and temporary encoding registration for unlisted instructions (U-120)."""

from __future__ import annotations

import fcntl
import os
import re
import shutil
import textwrap
from collections.abc import Callable, Iterable, Iterator
from functools import cache
from pathlib import Path as FsPath
from tempfile import TemporaryDirectory
from typing import Any, Protocol

import pytest
from ruamel.yaml import YAML

from bedrock.declaration.error import LoadError
from bedrock.declaration.key import Pattern
from bedrock.declaration.path import Path
from bedrock.declaration.specification import read_listing
from bedrock.instruction.form import InstructionForm
from bedrock.opcode_space import OpcodeSpace, Space
from bedrock.specification import Isa, load_isa

SPEC_ROOT = FsPath(__file__).resolve().parents[3]
DECLARATION = "instruction.yaml"
PAYLOAD_BITS = (8, 16, 32, 64)
PLACEHOLDER_BITS = 64

_INSTRUCTION_REF = re.compile(r"\\BedrockRef(?:\[[^\]]*\])?\{isa/(?:extensions/[^/{}]+/)?instructions/([A-Za-z0-9]+)\}")
_DECLARED_INSTRUCTION = re.compile(r"\bisa/(?:extensions/[^/\s,\]]+/)?instructions/([A-Za-z0-9]+)\b")


def _instruction_directories(isa_dir: FsPath) -> Iterator[tuple[FsPath, FsPath]]:
    units = [isa_dir]
    ext_root = isa_dir / "extensions"
    if ext_root.is_dir():
        units.extend(sorted(path for path in ext_root.iterdir() if path.is_dir()))
    for unit in units:
        directory = unit / "instructions"
        if not directory.is_dir():
            continue
        for member in sorted(directory.iterdir()):
            if (member / DECLARATION).is_file():
                yield directory, member


def _listed(directory: FsPath) -> set[str]:
    listing = directory / DECLARATION
    if not listing.is_file():
        return set()
    return set(read_listing(directory, DECLARATION))


def _dump_yaml(declarations: dict[FsPath, dict[str, Any]]) -> None:
    yaml = YAML()
    yaml.width = 4096
    for path, data in declarations.items():
        with path.open("w", encoding="utf-8") as handle:
            yaml.dump(data, handle)


def _field_width(operand: Any, letter: str, where: str) -> int:
    for width in range(1, PLACEHOLDER_BITS + 1):
        try:
            operand.check_encoding_width(width, where)
        except LoadError:
            continue
        return width
    raise LoadError(f"{where}: field {letter} ({operand.name}) takes no width up to {PLACEHOLDER_BITS}")


def _payload_bits(operand: Any, where: str) -> int:
    for bits in PAYLOAD_BITS:
        try:
            operand.check_payload_bits(bits, where)
        except LoadError:
            continue
        return bits
    raise LoadError(f"{where}: payload {operand.name} takes none of {PAYLOAD_BITS}")


def _expanded_patterns(form: InstructionForm, encoding: Pattern, where: str) -> tuple[Pattern, ...]:
    patterns: tuple[Pattern, ...] = (encoding,)
    for letter, op in form.fields.items():
        run_width = encoding.single_run(letter).width
        restricted = op.allowed_encodings(run_width, f"{where}.fields.{letter}")
        if restricted is not None:
            patterns = tuple(pat.with_value(letter, value) for pat in patterns for value in sorted(restricted))
    return patterns


def _prefixes(opcode_space: OpcodeSpace, space: Space, width: int) -> Iterator[str]:
    if width < 0:
        return
    if space.classes is None:
        for value in range((1 << width) - 1, -1, -1):
            yield format(value, f"0{width}b") if width else ""
        return
    rest = width - opcode_space.class_bits
    if rest < 0:
        return
    for selected in sorted(opcode_space.class_values(space), reverse=True):
        class_prefix = format(selected, f"0{opcode_space.class_bits}b")
        for value in range((1 << rest) - 1, -1, -1):
            yield class_prefix + (format(value, f"0{rest}b") if rest else "")


def _temporary_variant(
    form: InstructionForm,
    opcode_space: OpcodeSpace,
    taken: list[Pattern],
) -> dict[str, Any]:
    space = form.opcode_space.target
    where = f"temporary encoding in {space.path}"
    widths = {letter: _field_width(op, letter, f"{where}.fields.{letter}") for letter, op in form.fields.items()}
    bits = {name: _payload_bits(op, f"{where}.payload.{name}") for name, op in form.payload.items()}
    fields = "".join(letter * width for letter, width in widths.items())
    for prefix in _prefixes(opcode_space, space, space.bits - len(fields)):
        candidate = Pattern(prefix + fields)
        try:
            opcode_space.check_encoding(space, candidate, where)
        except LoadError:
            continue
        expanded = _expanded_patterns(form, candidate, where)
        if not any(pat.overlaps(other) for pat in expanded for other in taken):
            taken.extend(expanded)
            return {"encoding": candidate.bits, "bits": bits} if bits else {"encoding": candidate.bits}
    raise LoadError(f"{where}: no free encoding for {len(fields)} field bits")


def register_unlisted(root: FsPath, *, only: Iterable[str] | None = None) -> list[str]:
    """Register unlisted instructions in a mutable spec tree `root` with non-overlapping temporary encodings."""
    selected = None if only is None else {name.lower() for name in only}
    yaml = YAML()
    declarations: dict[FsPath, dict[str, Any]] = {}
    registered: list[str] = []

    for directory, member in _instruction_directories(root / "isa"):
        if member.name in _listed(directory):
            continue
        if selected is not None and member.name.lower() not in selected:
            continue
        with (directory / DECLARATION).open("a", encoding="utf-8") as listing:
            listing.write(f"- {member.name}\n")
        raw = yaml.load(member / DECLARATION)
        if not isinstance(raw, dict):
            raise LoadError(f"{member / DECLARATION}: instruction declaration must be a mapping")
        declarations[member / DECLARATION] = raw
        registered.append(member.name)

    if selected is not None:
        missing = sorted(selected - {name.lower() for name in registered})
        if missing:
            raise KeyError(f"unknown or already-listed instruction(s): {', '.join(missing)}")

    placeholders: dict[str, tuple[dict[str, Any], list[Pattern]]] = {}
    placeholder_keys: set[str] = set()
    for data in declarations.values():
        for form_raw in data.get("forms") or ():
            if not form_raw.get("variants"):
                fields = "".join(form_raw.get("fields") or ())
                enc = format(len(placeholders), f"0{PLACEHOLDER_BITS}b") + fields
                payload = {str(name): PAYLOAD_BITS[0] for name in (form_raw.get("payload") or ())}
                variant = {"encoding": enc, "bits": payload} if payload else {"encoding": enc}
                form_raw["variants"] = [variant]
                placeholders[enc] = (form_raw, [])
                placeholder_keys.add(enc)

    _dump_yaml(declarations)
    if not placeholders:
        return registered

    isa = load_isa(root, check=False)
    opcode_space = isa.opcode_space()
    taken: dict[Path, list[Pattern]] = {}
    to_assign: list[tuple[InstructionForm, dict[str, Any]]] = []
    for inst in isa.instructions():
        for form in inst.forms:
            first_enc = form.variants[0].encoding.bits
            space_path = form.opcode_space.target.path
            if first_enc in placeholder_keys:
                to_assign.append((form, placeholders[first_enc][0]))
            else:
                where = f"{inst.path} {space_path}"
                bucket = taken.setdefault(space_path, [])
                for variant in form.variants:
                    bucket.extend(_expanded_patterns(form, variant.encoding, where))

    for form, form_raw in to_assign:
        space_path = form.opcode_space.target.path
        form_raw["variants"] = [_temporary_variant(form, opcode_space, taken.setdefault(space_path, []))]

    _dump_yaml(declarations)
    return registered


def once(tmp_path_factory: pytest.TempPathFactory, name: str, build_fn: Callable[[FsPath], None]) -> FsPath:
    """Create a directory under pytest's temp root once across xdist workers."""
    base = tmp_path_factory.getbasetemp()
    directory = (base.parent if "PYTEST_XDIST_WORKER" in os.environ else base) / name
    directory.mkdir(parents=True, exist_ok=True)
    with (directory / ".lock").open("w", encoding="utf-8") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        ready = directory / ".ready"
        if not ready.exists():
            build_fn(directory)
            ready.touch()
    return directory


def _copy_isa(root: FsPath) -> None:
    def ignore(directory: str, names: list[str]) -> set[str]:
        if FsPath(directory) == SPEC_ROOT / "isa":
            return {"engine", "__pycache__"}
        return set(shutil.ignore_patterns("__pycache__")(directory, names))

    shutil.copytree(SPEC_ROOT / "isa", root / "isa", ignore=ignore)


def _read_only(directory: FsPath) -> None:
    for here, _, files in os.walk(directory):
        for name in [*files, "."]:
            path = FsPath(here, name)
            if not path.is_symlink():
                path.chmod(path.stat().st_mode & ~0o222)


def _writable(directory: FsPath) -> None:
    for here, _, files in os.walk(directory):
        for path in [FsPath(here), *(FsPath(here, name) for name in files)]:
            path.chmod(path.stat().st_mode | 0o200)


@cache
def _referenced_by(name: str) -> frozenset[str]:
    return frozenset(
        found.lower()
        for prose in (SPEC_ROOT / "isa").glob(f"**/instructions/{name}/*.tex")
        for found in _INSTRUCTION_REF.findall(prose.read_text(encoding="utf-8"))
    )


@cache
def _declared() -> frozenset[str]:
    return frozenset(
        found.lower()
        for declaration in (SPEC_ROOT / "isa").glob("**/*.yaml")
        if "instructions" not in declaration.relative_to(SPEC_ROOT / "isa").parts and "engine" not in declaration.parts
        for found in _DECLARED_INSTRUCTION.findall(declaration.read_text(encoding="utf-8"))
    )


def _with_referenced(keep: set[str]) -> set[str]:
    keep |= _declared()
    pending = list(keep)
    while pending:
        for found in _referenced_by(pending.pop()) - keep:
            keep.add(found)
            pending.append(found)
    return keep


def _kept(listing: FsPath, source: FsPath, keep: Iterable[str]) -> None:
    names = read_listing(source.parent, source.name)
    listing.write_text("".join(f"- {name}\n" for name in names if name in keep), encoding="utf-8")


def _link_spec(root: FsPath, source: FsPath, instructions: Iterable[str], extensions: Iterable[str] | None) -> None:
    keep = _with_referenced(set(instructions))
    kept_extensions = None if extensions is None else set(extensions)

    def members(target: FsPath, src: FsPath) -> None:
        target.mkdir()
        for entry in src.iterdir():
            if entry.name == "instruction.yaml":
                _kept(target / entry.name, entry, keep)
            elif not entry.is_dir() or entry.name in keep:
                (target / entry.name).symlink_to(entry)

    def unit(target: FsPath, src: FsPath, skipped: tuple[str, ...] = ()) -> None:
        target.mkdir(parents=True)
        for entry in src.iterdir():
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


class Tree:
    """Mutable copy of a filtered ISA tree keeping selected instructions and extensions."""

    def __init__(
        self,
        root: FsPath,
        source: FsPath,
        instructions: Iterable[str] = (),
        extensions: Iterable[str] | None = None,
    ) -> None:
        self.root = root
        with TemporaryDirectory() as links:
            _link_spec(FsPath(links), source, instructions, extensions)
            shutil.copytree(FsPath(links, "isa"), root / "isa", ignore=shutil.ignore_patterns("__pycache__"))
        _writable(root / "isa")

    def load(self) -> Isa:
        return load_isa(self.root)

    def write(self, relative: str, body: str) -> None:
        path = self.root / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(textwrap.dedent(body), encoding="utf-8")

    def append(self, listing: str, member: str) -> None:
        path = self.root / listing
        text = path.read_text(encoding="utf-8") if path.exists() else ""
        path.write_text(text + f"- {member}\n", encoding="utf-8")


class MakeTree(Protocol):
    """Factory creating a mutable `Tree` backed by the session's unlisted-registered `spec_root`."""

    def __call__(self, instructions: Iterable[str] = (), extensions: Iterable[str] | None = None) -> Tree: ...


@pytest.fixture(scope="session")
def spec_root(tmp_path_factory: pytest.TempPathFactory) -> FsPath:
    """Read-only ISA spec copy with all unlisted instructions temporarily registered."""

    def prepare(directory: FsPath) -> None:
        _copy_isa(directory)
        register_unlisted(directory)
        _read_only(directory / "isa")

    return once(tmp_path_factory, "isa_spec", prepare)


@pytest.fixture(scope="session")
def isa_spec(spec_root: FsPath) -> Isa:
    """Loaded `Isa` from `spec_root` including all unlisted instructions."""
    return load_isa(spec_root)


@pytest.fixture
def make_tree(tmp_path: FsPath, spec_root: FsPath) -> MakeTree:
    def make(instructions: Iterable[str] = (), extensions: Iterable[str] | None = None) -> Tree:
        return Tree(tmp_path, spec_root / "isa", instructions, extensions)

    return make


@pytest.fixture(scope="session")
def llvm_build() -> FsPath:
    """The llvm-project build directory named by `BEDROCK_LLVM_BUILD`."""
    value = os.environ.get("BEDROCK_LLVM_BUILD")
    if not value:
        pytest.fail("BEDROCK_LLVM_BUILD names no llvm-project build directory")
    build = FsPath(value)
    if not (build / "bin/llvm-mc").is_file() or not (build / "bin/llvm-tblgen").is_file():
        pytest.fail(f"{build} lacks bin/llvm-mc or bin/llvm-tblgen")
    return build


@pytest.fixture
def register_unlisted_fn() -> Callable[..., list[str]]:
    return register_unlisted
