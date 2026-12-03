"""An extension's engine module that is missing is skipped; one whose own imports fail stops the generator."""

from __future__ import annotations

import sys
from pathlib import Path

import pytest

from bedrock.document import fragments
from bedrock.instruction.kind import INSTRUCTIONS
from bedrock.isa import IsaSpec
from bedrock.sail.cpuid import execute_checks

BROKEN = "import bedrock_no_such_module\n"


def _break(monkeypatch: pytest.MonkeyPatch, tmp_path: Path, module: str) -> None:
    """Puts a module bedrock.fp.<module> whose import fails ahead of the FP engine's own."""
    (tmp_path / "bedrock/fp").mkdir(parents=True)
    (tmp_path / f"bedrock/fp/{module}.py").write_text(BROKEN)
    monkeypatch.syspath_prepend(str(tmp_path))
    monkeypatch.delitem(sys.modules, f"bedrock.fp.{module}", raising=False)


def test_missing_document_module_is_skipped(spec: IsaSpec, spec_root: Path) -> None:
    assert not (spec_root / "isa/extensions/vector/engine/bedrock/vector/document.py").exists()
    assert fragments(spec, spec_root)


def test_broken_document_module_fails(
    spec: IsaSpec, spec_root: Path, monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    _break(monkeypatch, tmp_path, "document")
    with pytest.raises(ModuleNotFoundError, match="bedrock_no_such_module"):
        fragments(spec, spec_root)


def test_broken_sail_module_fails(spec: IsaSpec, monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    _break(monkeypatch, tmp_path, "sail")
    instruction = next(iter(spec.base.content(INSTRUCTIONS) or ()))
    with pytest.raises(ModuleNotFoundError, match="bedrock_no_such_module"):
        execute_checks(spec, instruction)
