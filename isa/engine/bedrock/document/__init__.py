"""The ISA reference document: the base's fragments, the lookup of fragment paths and the chapter order."""

from __future__ import annotations

import importlib
from dataclasses import replace
from functools import cache, partial
from pathlib import Path
from tempfile import TemporaryDirectory
from types import ModuleType
from typing import Any

from bedrock.collection import Collection
from bedrock.control_register.kind import CONTROL_REGISTERS
from bedrock.cpuid.kind import CPUID_CLASSES
from bedrock.debug import TriggerSlot
from bedrock.document import (
    condition,
    control_register,
    cpuid,
    debug,
    ea,
    encoding,
    event,
    execution,
    extension,
    field_index,
    instruction,
    memory,
    page_table,
    register,
    size,
    state_record,
    term,
)
from bedrock.document.sail import SailReference, sail_reference
from bedrock.ea.profile import EaProfile
from bedrock.event.frame import EventFrame
from bedrock.event.kind import ERROR_CODES, EVENT_CLASSES, FRAME_TYPES
from bedrock.format import Format
from bedrock.generator import TEMPLATES as COMMON_TEMPLATES
from bedrock.generator import Fragment, Lookup
from bedrock.generator.document import ANCHOR, Document, Render
from bedrock.generator.latex import environment, label
from bedrock.instruction.kind import INSTRUCTIONS
from bedrock.isa import IsaSpec
from bedrock.opcode_space.table import OpcodeSpaceTable
from bedrock.operand_table.condition_code import ConditionCodeTable
from bedrock.operand_table.memory_order import MemoryOrderTable
from bedrock.page_table import PageTable
from bedrock.register.kind import REGISTERS
from bedrock.size.table import SizeTable
from bedrock.stack_record.kind import STACK_RECORDS
from bedrock.state_record import StateRecord
from bedrock.state_record.kind import STATE_RECORDS
from bedrock.unit import Unit

FRAGMENTS = (
    ANCHOR,
    Fragment(Unit, "terms", term.terms),
    Fragment(Unit, "field_index", field_index.field_index),
    Fragment(CONTROL_REGISTERS, "selectors", control_register.selectors),
    Fragment(CONTROL_REGISTERS, "formats", control_register.formats),
    Fragment(CPUID_CLASSES, "selector", cpuid.selector),
    Fragment(CPUID_CLASSES, "classes", cpuid.classes),
    Fragment(CPUID_CLASSES, "directory", cpuid.directory),
    Fragment(OpcodeSpaceTable, "headers", encoding.headers),
    Fragment(OpcodeSpaceTable, "lengths", encoding.lengths),
    Fragment(OpcodeSpaceTable, "spaces", encoding.spaces),
    Fragment(SizeTable, "subfields", size.subfields),
    Fragment(SizeTable, "integer_ranges", size.integer_ranges),
    Fragment(SizeTable, "integer_formats", size.integer_formats),
    Fragment(ConditionCodeTable, "conditions", condition.conditions),
    Fragment(EVENT_CLASSES, "classes", event.classes),
    Fragment(EVENT_CLASSES, "own_error_codes", event.own_error_codes),
    Fragment(EventFrame, "frame", event.frame),
    Fragment(MemoryOrderTable, "orders", memory.orders),
    Fragment(PageTable, "formats", page_table.formats),
    Fragment(PageTable, "levels", page_table.levels),
    Fragment(PageTable, "walks", page_table.walks),
    Fragment(PageTable, "descriptors", page_table.descriptors),
    Fragment(TriggerSlot, "words", debug.words),
    Fragment(Format, "layout", register.format_layout),
)

TEMPLATES = Path(__file__).parent / "templates"
# The chapter directory of the instruction entries, in the base and in each extension that has instructions.
INSTRUCTION_REFERENCE = "instruction_reference"
# An extension's own part of the document, if its engine has one: bedrock.<directory>.document with any of
# FRAGMENTS, INSTRUCTION_SECTIONS and TEMPLATES (the directory of its templates).
EXTENSION_MODULE = "bedrock.{directory}.document"


def _extension_modules(spec: IsaSpec) -> list[ModuleType]:
    modules = []
    for unit in spec.extensions:
        try:
            modules.append(importlib.import_module(EXTENSION_MODULE.format(directory=Path(unit.root).name)))
        except ModuleNotFoundError:
            continue
    return modules


def fragments(spec: IsaSpec, root: Path, chosen: set[str] | None = None) -> list[Fragment]:
    """Every fragment of the reference. With chosen, the instruction entries and the Sail Helpers section show only
    the instructions it names and the helpers that they call. The instruction entries and the Sail Helpers section
    type-check the Sail model once, at the first of them that renders.
    """
    modules = _extension_modules(spec)
    sections = [section for module in modules for section in getattr(module, "INSTRUCTION_SECTIONS", ())]

    @cache
    def model() -> SailReference:
        with TemporaryDirectory() as directory:
            return sail_reference(spec, root, Path(directory))

    found = [
        *FRAGMENTS,
        Fragment(INSTRUCTIONS, "entries", partial(instruction.entries, sections=sections, sail=model, chosen=chosen)),
        Fragment(INSTRUCTIONS, "summary", partial(instruction.summary, spec=spec, chosen=chosen)),
        Fragment(INSTRUCTIONS, "sail_helpers", partial(instruction.sail_helpers, sail=model, spec=spec, chosen=chosen)),
        Fragment(INSTRUCTIONS, "flag_writers", partial(condition.flag_writers, spec=spec)),
        Fragment(INSTRUCTIONS, "flag_readers", partial(condition.flag_readers, spec=spec)),
        Fragment(INSTRUCTIONS, "stack_accesses", partial(execution.stack_accesses, spec=spec)),
        Fragment(INSTRUCTIONS, "memory_pairs", partial(execution.memory_pairs, spec=spec)),
        Fragment(STACK_RECORDS, "stack_records", partial(execution.stack_records, spec=spec)),
        Fragment(StateRecord, "record", partial(state_record.record, spec=spec)),
        Fragment(STATE_RECORDS, "transfers", partial(state_record.transfers, spec=spec)),
        Fragment(INSTRUCTIONS, "supervisor", partial(instruction.supervisor, spec=spec)),
        Fragment(ConditionCodeTable, "consumers", partial(condition.consumers, spec=spec)),
        Fragment(MemoryOrderTable, "atomics", partial(memory.atomics, spec=spec)),
        Fragment(EVENT_CLASSES, "events", partial(event.events, spec=spec)),
        Fragment(FRAME_TYPES, "frame_types", partial(event.frame_types, spec=spec)),
        Fragment(ERROR_CODES, "error_codes", partial(event.error_codes, spec=spec)),
        Fragment(REGISTERS, "groups", partial(register.groups, spec=spec)),
        Fragment(CPUID_CLASSES, "leaves", partial(cpuid.leaves, spec=spec)),
        Fragment(Unit, "discovery", partial(cpuid.discovery, spec=spec)),
        Fragment(Unit, "extensions", partial(extension.extensions, spec=spec)),
        Fragment(SizeTable, "sizes", partial(size.sizes, spec=spec)),
        Fragment(OpcodeSpaceTable, "record", partial(encoding.record, spec=spec)),
        Fragment(OpcodeSpaceTable, "examples", partial(encoding.examples, spec=spec)),
        Fragment(EaProfile, "compact", ea.compact),
        Fragment(EaProfile, "descriptors", ea.descriptors),
        Fragment(EaProfile, "forms", ea.forms),
        Fragment(EaProfile, "unused", partial(ea.unused, spec=spec)),
        Fragment(EaProfile, "updates", ea.updates),
    ]
    for module in modules:
        found.extend(getattr(module, "FRAGMENTS", ()))
    return found


def renderer(spec: IsaSpec, root: Path, chosen: set[str] | None = None) -> Render:
    """What the reference renders with: the base's templates, each extension's, then the common ones. With chosen,
    the instruction entries show only the instructions it names, and the Sail Helpers section the helpers they call.
    """
    extensions = [module.TEMPLATES for module in _extension_modules(spec) if hasattr(module, "TEMPLATES")]
    env = environment([TEMPLATES, *extensions, COMMON_TEMPLATES])
    return Render(root, env, list(spec.registry), lookup(spec), fragments(spec, root, chosen), added(spec))


def added(spec: IsaSpec) -> dict[str, str]:
    """Each declaration that an extension adds inside a declaration of another unit, with the extension's name."""
    names = {unit.path: unit.name for unit in spec.units}
    found = {}
    for entity in spec.registry:
        declaration = entity.path.split("#", 1)[0]
        owner = spec.registry.origin(entity.path)
        if declaration != entity.path and spec.registry.origin(declaration) != owner:
            found[entity.path] = names[owner]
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
    """The base's chapters in its chapters/chapter.yaml order (U-022). An extension's chapter of the same name as a base
    chapter joins that chapter as a part, in unit order; each other chapter of an extension follows the base's
    chapters. The first part or chapter of each extension is where a link to the extension goes.
    """
    chapters: list[list[str]] = []
    joined: dict[str, list[str]] = {}
    anchors = {}
    for unit in spec.units:
        listing = root / unit.root / "chapters/chapter.yaml"
        if not listing.is_file():
            continue
        names = [line[2:].strip() for line in listing.read_text().splitlines() if line.startswith("- ")]
        for number, name in enumerate(names):
            file = f"{unit.root}/chapters/{name}/chapter.tex"
            if number == 0 and unit is not spec.base:
                anchors[file] = label(unit.path)
            if unit is spec.base:
                joined[name] = [file]
                chapters.append(joined[name])
            elif name in joined:
                joined[name].append(file)
            else:
                chapters.append([file])
    return Document("Bedrock Programmer's Reference Manual", "PROGRAMMER'S REFERENCE MANUAL", chapters, anchors)


def select(document: Document, spec: IsaSpec, chapters: list[str], instructions: set[str] | None) -> Document:
    """The document with the named chapters, and with the Instruction Reference chapter when instructions is not None.
    That chapter then holds the base's part, which holds the chapter heading, and the part of each extension with an
    instruction in instructions. With neither, the whole document.
    """
    if instructions is None:
        return document.only(chapters) if chapters else document
    roots = {
        unit.root
        for unit in spec.units
        if unit is spec.base
        or any(instruction.name in instructions for instruction in unit.content(INSTRUCTIONS) or ())
    }
    files = set(document.only([INSTRUCTION_REFERENCE]).chapters[0])
    return replace(
        document,
        chapters=[
            [file for file in chapter if file not in files or str(Path(file).parents[2]) in roots]
            for chapter in document.only([*chapters, INSTRUCTION_REFERENCE]).chapters
        ],
    )
