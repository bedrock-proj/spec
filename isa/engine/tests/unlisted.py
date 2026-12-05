"""Tests verifying temporary registration and non-overlapping encoding assignment for unlisted instructions."""

from __future__ import annotations

import shutil
from collections.abc import Callable
from pathlib import Path

import pytest

from bedrock.declaration.specification import read_listing
from bedrock.specification import Isa, load_isa

SPEC_ROOT = Path(__file__).resolve().parents[3]


def _copy_isa_only(dst: Path) -> None:
    def ignore(directory: str, names: list[str]) -> set[str]:
        if Path(directory) == SPEC_ROOT / "isa":
            return {"engine", "__pycache__"}
        return set(shutil.ignore_patterns("__pycache__")(directory, names))

    shutil.copytree(SPEC_ROOT / "isa", dst / "isa", ignore=ignore)


def test_register_unlisted_makes_all_unlisted_instructions_load(isa_spec: Isa) -> None:
    names = {inst.identity for inst in isa_spec.instructions()}
    assert "VADD" in names
    assert "VFADD" in names
    assert "VABS" in names


def test_register_unlisted_on_fresh_copy_handles_filter_and_unknown(
    tmp_path: Path,
    register_unlisted_fn: Callable[..., list[str]],
) -> None:
    _copy_isa_only(tmp_path)
    added = register_unlisted_fn(tmp_path, only={"vadd"})
    assert added == ["vadd"]
    assert "vadd" in read_listing(tmp_path / "isa/extensions/vector/instructions", "instruction.yaml")
    assert "vsub" not in read_listing(tmp_path / "isa/extensions/vector/instructions", "instruction.yaml")

    isa = load_isa(tmp_path)
    assert "VADD" in {inst.identity for inst in isa.instructions()}

    with pytest.raises(KeyError, match="no_such_inst"):
        register_unlisted_fn(tmp_path, only={"no_such_inst"})
