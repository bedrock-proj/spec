"""Verify engine and style paths do not repeat ancestor words below their portion root."""

from __future__ import annotations

import re
from pathlib import Path

from ruamel.yaml import YAML

SPEC_ROOT = Path(__file__).resolve().parents[3]

_SUFFIXES = (
    ".tex.j2",
    ".td.j2",
    ".sail.j2",
    ".sail_project.j2",
    ".py",
    ".sty",
    ".tex",
    ".lark",
    ".j2",
)

TEMPORARY_DISABLED_BY_AREA: dict[str, tuple[str, ...]] = {
    "5.3_isa_lower": ("isa/engine/bedrock/cpuid/cpuid_class",),
    "5.4_isa_state": (
        "isa/engine/bedrock/event/event_class.py",
        "isa/engine/bedrock/slot_record/slot.py",
    ),
    "5.5_isa_upper": ("isa/engine/bedrock/instruction/operand/next_instruction.py",),
}


def _words(component: str) -> set[str]:
    stem = component
    for suffix in _SUFFIXES:
        if stem.endswith(suffix):
            stem = stem.removesuffix(suffix)
            break
    if stem in {"__init__", "__main__"}:
        return set()
    return {word.lower() for word in re.split(r"[_-]+", stem) if word}


def _portion_roots() -> list[Path]:
    listing = YAML(typ="safe").load(SPEC_ROOT / "isa/extensions/extension.yaml")
    assert isinstance(listing, list)
    extension_roots = [
        SPEC_ROOT / "isa/extensions" / str(ext) / "engine/bedrock" / str(ext)
        for ext in sorted(str(item) for item in listing)
        if (SPEC_ROOT / "isa/extensions" / str(ext) / "engine").is_dir()
    ]
    return [
        SPEC_ROOT / "engine/bedrock",
        SPEC_ROOT / "isa/engine/bedrock",
        *extension_roots,
        SPEC_ROOT / "elf/engine/bedrock/elf",
        SPEC_ROOT / "c/abi/engine/bedrock/c_abi",
        SPEC_ROOT / "style",
    ]


def test_no_repeated_ancestor_words_in_paths() -> None:
    ignored = {path for paths in TEMPORARY_DISABLED_BY_AREA.values() for path in paths}
    violations: list[tuple[str, list[str]]] = []

    for root in _portion_roots():
        for entry in sorted(root.rglob("*")):
            if "__pycache__" in entry.parts or entry.name.startswith("."):
                continue
            rel_repo = entry.relative_to(SPEC_ROOT).as_posix()
            if rel_repo in ignored:
                continue
            rel_root = entry.relative_to(root)
            ancestor_words: set[str] = set()
            for ancestor in rel_root.parts[:-1]:
                ancestor_words |= _words(ancestor)
            overlap = sorted(ancestor_words & _words(rel_root.parts[-1]))
            if overlap:
                violations.append((rel_repo, overlap))

    assert not violations, f"Paths repeating ancestor words: {violations}"
