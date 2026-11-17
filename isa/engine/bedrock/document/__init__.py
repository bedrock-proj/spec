"""The ISA reference document: the base's fragments, the lookup of fragment paths and the chapter order."""

from __future__ import annotations

import importlib
from pathlib import Path
from typing import Any

from bedrock.collection import Collection
from bedrock.control_register.kind import CONTROL_REGISTERS
from bedrock.document import control_register, instruction, term
from bedrock.generator import Fragment, Lookup
from bedrock.generator.document import Document
from bedrock.instruction.kind import INSTRUCTIONS
from bedrock.isa import IsaSpec
from bedrock.unit import Unit

FRAGMENTS = (
    Fragment(Unit, "terms", term.terms),
    Fragment(CONTROL_REGISTERS, "selectors", control_register.selectors),
    Fragment(CONTROL_REGISTERS, "formats", control_register.formats),
    Fragment(INSTRUCTIONS, "entries", instruction.entries),
)

TEMPLATES = Path(__file__).parent / "templates"
# An extension's own fragments: FRAGMENTS of bedrock.<directory>.document, if its engine has one.
EXTENSION_MODULE = "bedrock.{directory}.document"


def fragments(spec: IsaSpec) -> list[Fragment]:
    found = list(FRAGMENTS)
    for unit in spec.extensions:
        try:
            module = importlib.import_module(EXTENSION_MODULE.format(directory=Path(unit.root).name))
        except ModuleNotFoundError:
            continue
        found.extend(getattr(module, "FRAGMENTS", ()))
    return found


def lookup(spec: IsaSpec) -> Lookup:
    """A path names a declaration, or a unit's collection (tagged with its kind)."""
    collections: dict[str, tuple[Any, Any]] = {}
    for unit in spec.units:
        for kind, content in unit.contents():
            if isinstance(content, Collection) and content.path is not None:
                collections[content.path] = (content, kind)

    def find(path: str) -> tuple[Any, Any] | None:
        entity = spec.registry.get(path)
        return (entity, None) if entity is not None else collections.get(path)

    return find


def reference(spec: IsaSpec, root: Path) -> Document:
    """The base's chapters, then each extension's, in each unit's chapters/chapter.yaml order (U-022)."""
    chapters = []
    for unit in spec.units:
        listing = root / unit.root / "chapters/chapter.yaml"
        if listing.is_file():
            names = [line[2:].strip() for line in listing.read_text().splitlines() if line.startswith("- ")]
            chapters += [f"{unit.root}/chapters/{name}/chapter.tex" for name in names]
    return Document("Bedrock Programmer's Reference Manual", "PROGRAMMER'S REFERENCE MANUAL", chapters)
