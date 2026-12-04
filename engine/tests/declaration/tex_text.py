"""Unit tests for TexText purity and LaTeX dependency isolation in declaration/."""

from __future__ import annotations

import ast
from pathlib import Path

import pytest
from pydantic import BaseModel, ValidationError

from bedrock.declaration.tex_text import TexText

SPEC_ROOT = Path(__file__).resolve().parents[3]
FORBIDDEN_PACKAGES = {"markupsafe", "pylatexenc", "bedrock.latex"}


class _ProseDoc(BaseModel):
    description: TexText


def test_tex_text_is_pure_str_subclass() -> None:
    parsed = _ProseDoc.model_validate({"description": "Computes $x + 1$."})
    assert isinstance(parsed.description, TexText)
    assert isinstance(parsed.description, str)
    assert parsed.description == "Computes $x + 1$."

    with pytest.raises(ValidationError):
        _ProseDoc.model_validate({"description": 123})


def test_declaration_package_does_not_import_latex_or_escape_libs() -> None:
    decl_dir = SPEC_ROOT / "engine/bedrock/declaration"
    offenders: list[tuple[str, str]] = []
    for py in sorted(decl_dir.rglob("*.py")):
        tree = ast.parse(py.read_text(encoding="utf-8"), filename=str(py))
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                for alias in node.names:
                    if any(alias.name == f or alias.name.startswith(f"{f}.") for f in FORBIDDEN_PACKAGES):
                        offenders.append((py.name, alias.name))
            elif isinstance(node, ast.ImportFrom) and node.module is not None:
                if any(node.module == f or node.module.startswith(f"{f}.") for f in FORBIDDEN_PACKAGES):
                    offenders.append((py.name, node.module))
    assert not offenders
