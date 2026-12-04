"""Unit tests for `prose:` `.tex` attachment resolution."""

from __future__ import annotations

from pathlib import Path

import pytest

from bedrock.declaration.error import LoadError
from bedrock.declaration.prose import resolve_prose


def test_resolve_prose_succeeds_and_rejects_errors(tmp_path: Path) -> None:
    (tmp_path / "semantics.tex").write_text("Semantics.\n", encoding="utf-8")
    refs = resolve_prose(["semantics"], tmp_path, "isa/instructions/add/instruction.yaml", "isa/instructions/ADD")
    assert len(refs) == 1
    assert refs[0].name == "semantics"
    assert refs[0].file == tmp_path / "semantics.tex"

    with pytest.raises(LoadError, match="does not exist"):
        resolve_prose(["missing"], tmp_path, "isa/instructions/add/instruction.yaml")

    with pytest.raises(LoadError, match="duplicate"):
        resolve_prose(["semantics", "semantics"], tmp_path, "isa/instructions/add/instruction.yaml")

    with pytest.raises(LoadError, match="invalid prose name"):
        resolve_prose(["../escape"], tmp_path, "isa/instructions/add/instruction.yaml")
