"""The C ABI document: its chapters in c/abi/chapters/chapter.yaml order and the fragments of its declarations."""

from __future__ import annotations

from pathlib import Path
from typing import Any

from bedrock.c_abi.abi import CAbi, CAbiSpec
from bedrock.c_abi.atomic import ATOMIC_PRIMITIVES, RMW_LOWERINGS
from bedrock.c_abi.call_relocation import CallRelocations
from bedrock.c_abi.data_model import DataModel
from bedrock.c_abi.document import tables
from bedrock.c_abi.helper import HELPERS, HelperKind
from bedrock.c_abi.memory_order import COrders
from bedrock.c_abi.preservation import Preservation
from bedrock.c_abi.returns import Returns
from bedrock.c_abi.stack import Stack
from bedrock.collection import Collection
from bedrock.document import TEMPLATES as ISA_TEMPLATES
from bedrock.document.term import terms
from bedrock.generator import TEMPLATES as COMMON_TEMPLATES
from bedrock.generator import Fragment, Lookup
from bedrock.generator.document import ANCHOR, Document, Render
from bedrock.generator.latex import environment
from bedrock.loader.listing import read_listing
from bedrock.path import child_path, last_name, parent_path
from bedrock.stack_record import StackRecord
from bedrock.term.kind import TERMS

TEMPLATES = Path(__file__).parent / "templates"
# An example in \BedrockFragment is <owner path>/examples/<name>, and its fragment is tagged EXAMPLE. Its source is
# <name>.s in the directory of the Calling Convention Examples chapter.
EXAMPLES = "examples"
EXAMPLE = object()
EXAMPLES_CHAPTER = "chapters/calling_convention_examples"


def fragments(spec: CAbiSpec) -> list[Fragment]:
    registry = spec.registry
    stack = registry.one(Stack)
    return [
        ANCHOR,
        Fragment(DataModel, "types", tables.data_model),
        Fragment(DataModel, "abbreviations", tables.abbreviations),
        Fragment(Preservation, "rows", lambda render, found: tables.preservation(render, found, registry)),
        Fragment(Returns, "kinds", tables.returns),
        Fragment(HELPERS, "int128", lambda render, found: tables.helpers(render, found, HelperKind.INT128)),
        Fragment(HELPERS, "conversion", lambda render, found: tables.helpers(render, found, HelperKind.CONVERSION)),
        Fragment(HELPERS, "complex", lambda render, found: tables.helpers(render, found, HelperKind.COMPLEX)),
        Fragment(HELPERS, "binary128", lambda render, found: tables.helpers(render, found, HelperKind.BINARY128)),
        Fragment(CallRelocations, "forms", tables.call_relocations),
        Fragment(
            ATOMIC_PRIMITIVES,
            "lowerings",
            lambda render, found: tables.lowerings(render, found, "Native Atomic Primitive Quick Reference"),
        ),
        Fragment(COrders, "orders", tables.memory_orders),
        Fragment(
            RMW_LOWERINGS, "lowerings", lambda render, found: tables.lowerings(render, found, "C Fetch RMW Lowering")
        ),
        Fragment(StackRecord, "callee_entry", lambda render, found: tables.callee_entry(render, found, stack)),
        Fragment(EXAMPLE, "listing", tables.listing),
        Fragment(TERMS, "terms", terms),
    ]


def examples_directory(root: Path, owner: CAbi) -> Path:
    """The directory of the assembly sources of the examples of the Calling Convention Examples chapter."""
    return root / owner.root / EXAMPLES_CHAPTER


def lookup(spec: CAbiSpec, root: Path) -> Lookup:
    """A path names a declaration of any specification, a collection of the C ABI (tagged with its kind), or an example
    (<owner path>/examples/<name>, tagged EXAMPLE).
    """
    examples = child_path(spec.owner.path, EXAMPLES)
    directory = examples_directory(root, spec.owner)
    collections: dict[str, tuple[Any, Any]] = {
        content.path: (content, kind)
        for kind, content in spec.contents.items()
        if isinstance(content, Collection) and content.path is not None
    }

    def find(path: str) -> tuple[Any, Any] | None:
        entity = spec.registry.get(path)
        if entity is not None:
            return entity, None
        if parent_path(path) == examples and (file := directory / f"{last_name(path)}.s").is_file():
            return file, EXAMPLE
        return collections.get(path)

    return find


def renderer(spec: CAbiSpec, root: Path) -> Render:
    """The C ABI's templates, the ISA's (the terminology) and the common ones. The entities are the C ABI's own; a link
    to an ISA or ELF ABI declaration shows its name, since the document has no anchor for it.
    """
    env = environment([TEMPLATES, ISA_TEMPLATES, COMMON_TEMPLATES])
    return Render(root, env, spec.own(), lookup(spec, root), fragments(spec))


def reference(spec: CAbiSpec, root: Path) -> Document:
    """The chapters in c/abi/chapters/chapter.yaml order."""
    names = read_listing(root, f"{spec.owner.root}/chapters/chapter.yaml")
    chapters = [[f"{spec.owner.root}/chapters/{name}/chapter.tex"] for name in names]
    return Document("Bedrock C ABI", "C ABI", chapters)
