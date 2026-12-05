"""The Sail that the declarations give (Contract 1, `python3 -m bedrock.sail`): the six files of each unit under
`base/` or `extensions/<extension>/`, and `bedrock.sail_project` that orders them with the hand-written Sail.
"""

from __future__ import annotations

from collections.abc import Callable
from pathlib import Path
from typing import Any

from jinja2 import Environment, FileSystemLoader, StrictUndefined

from bedrock.sail.declaration.entity import identifier
from bedrock.sail.specification import project
from bedrock.sail.unit import unit_sail
from bedrock.specification import Isa
from bedrock.template import TemplateResolver

TEMPLATES = Path(__file__).resolve().parent
PROJECT = "bedrock.sail_project"


def _binary(value: int, width: int) -> str:
    """`value` as a Sail bit-vector literal of `width` bits."""
    return f"{value:#0{width + 2}b}"


def _hexadecimal(value: int, width: int) -> str:
    """`value` as a Sail bit-vector literal of `width` bits, in hexadecimal when `width` is a multiple of 4."""
    return f"{value:#0{width // 4 + 2}x}" if width % 4 == 0 else _binary(value, width)


def _string(text: str) -> str:
    """`text` as a Sail string literal."""
    return '"' + text.replace("\\", "\\\\").replace('"', '\\"') + '"'


def _environment() -> Environment:
    environment = Environment(
        loader=FileSystemLoader(TEMPLATES),
        autoescape=False,
        undefined=StrictUndefined,
        trim_blocks=True,
        lstrip_blocks=True,
        keep_trailing_newline=True,
    )
    environment.filters["bits"] = _binary
    environment.filters["hex"] = _hexadecimal
    environment.filters["string_literal"] = _string
    environment.filters["identifier"] = identifier
    return environment


def _resolver(isa: Isa, environment: Environment) -> TemplateResolver:
    """Templates for the types of the model and of this consumer, each extension's before the base ones."""
    roots: list[tuple[str, Path]] = []
    for unit in isa.units.elements:
        root = isa.root / unit.root_dir / "engine" / "bedrock" / unit.package_name / "sail"
        if not unit.is_base and root.is_dir():
            package = f"bedrock.{unit.package_name}"
            roots += [(f"{package}.sail", root), (package, root)]
    return TemplateResolver(
        environment, [*roots, ("bedrock.sail", TEMPLATES), ("bedrock", TEMPLATES)], extension=".sail.j2"
    )


def generate(isa: Isa, output: Path) -> dict[str, str]:
    """The generated Sail of `isa` and the project for the output directory `output`, keyed by path under it."""
    environment = _environment()
    resolver = _resolver(isa, environment)
    macros: dict[tuple[type[Any], str], Callable[..., Any]] = {}

    def write(item: object, macro: str, *arguments: object) -> str:
        key = (type(item), macro)
        if key not in macros:
            macros[key] = resolver.resolve(type(item), macro)
        return str(macros[key](item, write, *arguments))

    files = {PROJECT: environment.get_template("project.sail_project.j2").render(project=project(isa, output))}
    for unit in isa.units.elements:
        found = unit_sail(isa, unit)
        for name, sections in found.files.items():
            written = [write(item, macro).strip() for macro, item in sections]
            files[f"{found.directory}/{name}.sail"] = "".join(f"{text}\n\n" for text in written).removesuffix("\n")
    return files


def write(files: dict[str, str], output: Path) -> None:
    """Write `files` under `output`."""
    for path, text in files.items():
        target = output / path
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(text, encoding="utf-8")
