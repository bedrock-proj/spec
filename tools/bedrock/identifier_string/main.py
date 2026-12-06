"""Code that turns an identifier into a string, or a string into an identifier, found in the engine sources.

A name in the code (a class, a field, a module) is never read as data: a file's location or kind is written where it is
needed, never derived from a name.
"""

import ast
import tomllib
from collections.abc import Sequence
from dataclasses import dataclass
from pathlib import Path

SPECIFICATION = Path(__file__).resolve().parents[3]

# Attributes that hand out an identifier as a string, or the identifiers of a class as strings.
_ATTRIBUTES = frozenset(
    {
        "__annotations__",
        "__dict__",
        "__module__",
        "__name__",
        "__qualname__",
        "get_type_hints",
        "model_computed_fields",
        "model_fields",
        "model_fields_set",
    }
)
# Names that read or reach an identifier given as a string.
_NAMES = frozenset({"__name__", "delattr", "dir", "getattr", "hasattr", "setattr", "vars"})
# Modules whose purpose is to read or reach identifiers.
_MODULES = frozenset({"importlib", "inspect"})
# Names of other modules that do the same.
_MODULE_NAMES = frozenset({("dataclasses", "fields"), ("operator", "attrgetter"), ("operator", "methodcaller")})


@dataclass(frozen=True)
class IdentifierStringFinding:
    """A place in `path` at `line` that turns an identifier into a string or back, by `construct`."""

    path: Path
    line: int
    construct: str

    def __str__(self) -> str:
        return f"{self.path}:{self.line}: {self.construct}"


def _module_findings(node: ast.Import | ast.ImportFrom) -> list[str]:
    if isinstance(node, ast.Import):
        return [alias.name for alias in node.names if alias.name.split(".")[0] in _MODULES]
    module = node.module or ""
    if module.split(".")[0] in _MODULES:
        return [module]
    return [f"{module}.{alias.name}" for alias in node.names if (module, alias.name) in _MODULE_NAMES]


def find_identifier_strings(path: Path, source: str) -> list[IdentifierStringFinding]:
    """The places in `source`, read from `path`, that turn an identifier into a string or back."""
    findings: list[IdentifierStringFinding] = []
    for node in ast.walk(ast.parse(source, filename=str(path))):
        if isinstance(node, ast.Attribute):
            if node.attr in _ATTRIBUTES:
                findings.append(IdentifierStringFinding(path, node.lineno, f".{node.attr}"))
            elif isinstance(node.value, ast.Name) and (node.value.id, node.attr) in _MODULE_NAMES:
                findings.append(IdentifierStringFinding(path, node.lineno, f"{node.value.id}.{node.attr}"))
        elif isinstance(node, ast.Name) and node.id in _NAMES:
            findings.append(IdentifierStringFinding(path, node.lineno, node.id))
        elif isinstance(node, ast.Import | ast.ImportFrom):
            line = node.lineno
            findings.extend(IdentifierStringFinding(path, line, f"import {name}") for name in _module_findings(node))
    return findings


def engine_sources() -> Sequence[Path]:
    """The Python files of every engine package that the wheel holds, and of the lint tools, without their tests."""
    with (SPECIFICATION / "pyproject.toml").open("rb") as file:
        project = tomllib.load(file)
    roots = [*project["tool"]["hatch"]["build"]["targets"]["wheel"]["packages"], "tools/bedrock"]
    return sorted(path for root in roots for path in (SPECIFICATION / root).rglob("*.py"))
