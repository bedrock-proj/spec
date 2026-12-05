"""Verify engine code contains no unused symbols beyond mechanical entry/framework usage."""

from __future__ import annotations

import ast
import enum
import importlib
import inspect
import re
import sys
import tomllib
from pathlib import Path

from jinja2 import Environment, nodes
from pydantic import BaseModel
from vulture.core import Vulture

SPEC_ROOT = Path(__file__).resolve().parents[3]

# The ELF ABI statements (task 5.11) read the symbol references of an assembler line.
TEMPORARY_DISABLED_BY_AREA: dict[str, tuple[tuple[str, str], ...]] = {
    "5.11_elf": (
        ("isa/engine/bedrock/assembler/__init__.py", "symbol_refs"),
        ("isa/engine/bedrock/assembler/statement.py", "quoted"),
    ),
}

# A rule, terminal or alias of a Lark grammar: a Lark Transformer calls the method of that name.
_GRAMMAR_NAME = re.compile(
    r"^\s*[?!]?([A-Za-z_][A-Za-z0-9_]*)(?:\.\d+)?\s*:|->\s*([A-Za-z_][A-Za-z0-9_]*)", re.MULTILINE
)


def _pyproject() -> dict[str, object]:
    return tomllib.loads((SPEC_ROOT / "pyproject.toml").read_text(encoding="utf-8"))


def _portion_paths() -> list[str]:
    data = _pyproject()
    mypy_section = data["tool"]
    assert isinstance(mypy_section, dict)
    mypy_cfg = mypy_section["mypy"]
    assert isinstance(mypy_cfg, dict)
    paths = mypy_cfg["mypy_path"]
    assert isinstance(paths, list)
    return [str(item) for item in paths]


def _template_names(portions: list[str]) -> set[str]:
    names: set[str] = set()
    tex_env = Environment(
        block_start_string="<%",
        block_end_string="%>",
        variable_start_string="<<",
        variable_end_string=">>",
        comment_start_string="<#",
        comment_end_string="#>",
    )
    default_env = Environment()
    for portion in portions:
        for j2 in (SPEC_ROOT / portion).rglob("*.j2"):
            env = tex_env if j2.name.endswith(".tex.j2") else default_env
            parsed = env.parse(j2.read_text(encoding="utf-8"))
            for node in parsed.find_all((nodes.Getattr, nodes.Getitem, nodes.Name)):
                if isinstance(node, nodes.Getattr):
                    names.add(node.attr)
                elif isinstance(node, nodes.Name):
                    names.add(node.name)
                elif (
                    isinstance(node, nodes.Getitem)
                    and isinstance(node.arg, nodes.Const)
                    and isinstance(node.arg.value, str)
                ):
                    names.add(node.arg.value)
    return names


def _grammar_names(portions: list[str]) -> set[str]:
    return {
        name
        for portion in portions
        for grammar in (SPEC_ROOT / portion).rglob("*.lark")
        for found in _GRAMMAR_NAME.findall(grammar.read_text(encoding="utf-8"))
        for name in found
        if name
    }


def _is_external_module(module_name: str | None) -> bool:
    return module_name is not None and module_name != "builtins" and not module_name.startswith("bedrock")


def _contract_type_targets() -> set[str]:
    data = _pyproject()
    tool_section = data["tool"]
    assert isinstance(tool_section, dict)
    importlinter_section = tool_section["importlinter"]
    assert isinstance(importlinter_section, dict)
    raw_types = importlinter_section.get("contract_types", [])
    assert isinstance(raw_types, list)
    targets: set[str] = set()
    for entry in raw_types:
        if isinstance(entry, str) and ": " in entry:
            _, target = entry.split(": ", 1)
            targets.add(target.rsplit(".", 1)[-1])
    return targets


def _collect_python_exemptions(
    portions: list[str],
) -> tuple[set[str], set[tuple[str, str]], set[str], set[str], set[tuple[str, str]]]:
    for portion in reversed(portions):
        path_str = str((SPEC_ROOT / portion).resolve())
        if path_str not in sys.path:
            sys.path.insert(0, path_str)

    ext_mro_attrs: set[str] = set()
    ext_decorated: set[tuple[str, str]] = set()
    pydantic_fields: set[str] = set()
    enum_members: set[str] = set()
    dynamic_exports: set[tuple[str, str]] = set()
    contract_targets = _contract_type_targets()

    for portion in portions:
        base = (SPEC_ROOT / portion).resolve()
        for py in sorted((base / "bedrock").rglob("*.py")):
            if "__pycache__" in py.parts:
                continue
            rel_base = py.relative_to(base)
            parts = list(rel_base.parts)
            mod_name = ".".join(parts[:-1]) if parts[-1] == "__init__.py" else ".".join([*parts[:-1], py.stem])
            mod = importlib.import_module(mod_name)
            rel_repo = py.relative_to(SPEC_ROOT).as_posix()

            mod_vars = vars(mod)
            for obj in mod_vars.values():
                if isinstance(obj, type):
                    for base_cls in obj.__mro__[1:]:
                        if base_cls is not object and _is_external_module(getattr(base_cls, "__module__", None)):
                            ext_mro_attrs.update(vars(base_cls).keys())
                    if issubclass(obj, BaseModel):
                        pydantic_fields.update(obj.model_fields.keys())
                    if issubclass(obj, enum.Enum):
                        enum_members.update(obj.__members__.keys())
                    # A concrete class of an engine contract that the engine finds by its type (an operand kind of a
                    # generator, an extension's spelling) is used by that lookup.
                    if (
                        obj.__module__ == mod_name
                        and not inspect.isabstract(obj)
                        and any(
                            inspect.isabstract(base) and base.__module__.startswith("bedrock")
                            for base in obj.__mro__[1:]
                        )
                    ):
                        dynamic_exports.add((rel_repo, obj.__name__))

            if py.name == "__main__.py":
                for key in mod_vars:
                    if not key.startswith("_"):
                        dynamic_exports.add((rel_repo, key))
            mod_parts = mod_name.split(".")
            if len(mod_parts) == 3 and "extensions" in py.relative_to(SPEC_ROOT).parts:
                for key in mod_vars:
                    dynamic_exports.add((rel_repo, key))
            for target in contract_targets:
                if target in mod_vars:
                    dynamic_exports.add((rel_repo, target))

            tree = ast.parse(py.read_text(encoding="utf-8"), filename=rel_repo)
            for node in ast.walk(tree):
                if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)) and node.decorator_list:
                    for dec in node.decorator_list:
                        expr = dec.func if isinstance(dec, ast.Call) else dec
                        chain: list[str] = []
                        cur: ast.expr = expr
                        while isinstance(cur, ast.Attribute):
                            chain.append(cur.attr)
                            cur = cur.value
                        if isinstance(cur, ast.Name):
                            resolved: object = mod_vars.get(cur.id)
                            for attr in reversed(chain):
                                resolved = getattr(resolved, attr, None)
                            if _is_external_module(getattr(resolved, "__module__", None)):
                                ext_decorated.add((rel_repo, node.name))

    return ext_mro_attrs, ext_decorated, pydantic_fields, enum_members, dynamic_exports


def test_no_unused_code_in_engine() -> None:
    portions = _portion_paths()
    template_names = _template_names(portions) | _grammar_names(portions)
    ext_mro_attrs, ext_decorated, pydantic_fields, enum_members, dynamic_exports = _collect_python_exemptions(portions)
    ignored = {item for items in TEMPORARY_DISABLED_BY_AREA.values() for item in items}

    detector = Vulture()
    detector.scavenge([str(SPEC_ROOT / portion / "bedrock") for portion in portions])
    remaining: list[tuple[str, int, str, str]] = []
    for item in detector.get_unused_code(min_confidence=0):
        rel_repo = Path(item.filename).resolve().relative_to(SPEC_ROOT).as_posix()
        name = item.name
        if (
            name in template_names
            or name in ext_mro_attrs
            or (rel_repo, name) in ext_decorated
            or name in pydantic_fields
            or name in enum_members
            or (rel_repo, name) in dynamic_exports
            or (rel_repo, name) in ignored
        ):
            continue
        remaining.append((rel_repo, item.first_lineno, item.typ, name))

    assert not remaining, f"Unused code detected by vulture: {remaining}"
