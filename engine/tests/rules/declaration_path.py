"""Verify engine code and templates do not embed declaration path string literals."""

from __future__ import annotations

import ast
import re
import tomllib
from pathlib import Path

from bedrock.c_abi.abi import load_c_abi
from bedrock.elf.abi import load_elf
from bedrock.specification import load_isa

SPEC_ROOT = Path(__file__).resolve().parents[3]
_SPEC_ROOT_PATHS = {"isa", "elf", "c/abi"}

TEMPORARY_DISABLED_BY_AREA: dict[str, tuple[str, ...]] = {
    "5.8_isa_document": ("isa/engine/bedrock/document/templates/instruction.tex.j2",),
}


def _declaration_paths() -> set[str]:
    isa = load_isa(SPEC_ROOT)
    elf = load_elf(SPEC_ROOT, isa)
    c_abi = load_c_abi(SPEC_ROOT, elf)
    return {entity.path for entity in c_abi.registry if entity.path not in _SPEC_ROOT_PATHS}


def _docstring_nodes(tree: ast.AST) -> set[int]:
    ids: set[int] = set()
    for node in ast.walk(tree):
        if isinstance(node, (ast.Module, ast.ClassDef, ast.FunctionDef, ast.AsyncFunctionDef)) and node.body:
            first = node.body[0]
            if (
                isinstance(first, ast.Expr)
                and isinstance(first.value, ast.Constant)
                and isinstance(first.value.value, str)
            ):
                ids.add(id(first.value))
    return ids


def _engine_portion_bedrock_dirs() -> list[Path]:
    data = tomllib.loads((SPEC_ROOT / "pyproject.toml").read_text(encoding="utf-8"))
    portions: list[str] = data["tool"]["mypy"]["mypy_path"]
    return [SPEC_ROOT / portion / "bedrock" for portion in portions]


def test_no_declaration_path_literals_in_engine() -> None:
    paths = _declaration_paths()
    ignored = {item for items in TEMPORARY_DISABLED_BY_AREA.values() for item in items}
    joined = "|".join(re.escape(path) for path in sorted(paths, key=len, reverse=True))
    pattern = re.compile(rf"(?<![A-Za-z0-9_/#-])({joined})(?![A-Za-z0-9_#-])")
    violations: list[tuple[str, int, str]] = []

    for root in _engine_portion_bedrock_dirs():
        for py in sorted(root.rglob("*.py")):
            rel = py.relative_to(SPEC_ROOT).as_posix()
            if rel in ignored:
                continue
            tree = ast.parse(py.read_text(encoding="utf-8"), filename=rel)
            docstrings = _docstring_nodes(tree)
            for node in ast.walk(tree):
                if (
                    isinstance(node, ast.Constant)
                    and isinstance(node.value, str)
                    and id(node) not in docstrings
                    and node.value
                ):
                    text = node.value
                    if text in paths or any(
                        text.startswith(f"{path}/") or text.startswith(f"{path}#") for path in paths
                    ):
                        violations.append((rel, getattr(node, "lineno", 0), text))

        for j2 in sorted(root.rglob("*.j2")):
            rel = j2.relative_to(SPEC_ROOT).as_posix()
            if rel in ignored:
                continue
            content = j2.read_text(encoding="utf-8")
            for match in pattern.finditer(content):
                lineno = content[: match.start()].count("\n") + 1
                violations.append((rel, lineno, match.group(1)))

    assert not violations, f"Engine files contain declaration path literals: {violations}"
