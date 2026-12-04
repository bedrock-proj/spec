"""The ELF ABI document: its chapters in elf/chapters/chapter.yaml order and the fragments of its declarations."""

from __future__ import annotations

from pathlib import Path
from typing import Any

from bedrock.collection import Collection
from bedrock.document import TEMPLATES as ISA_TEMPLATES
from bedrock.document.term import terms
from bedrock.elf.abi import ElfSpec
from bedrock.elf.code_model import CodeModels
from bedrock.elf.document import code_model, dwarf, header, linking, loading, property, relocation, tls
from bedrock.elf.dwarf import DwarfNumbers
from bedrock.elf.header import Header
from bedrock.elf.linking import GlobalOffsetTable, PltEntry
from bedrock.elf.loading import EntryPointRules, EntryState, SectionFlags, SegmentPermissions
from bedrock.elf.property import ProgramProperties
from bedrock.elf.relocation.kind import RELOCATIONS
from bedrock.elf.relocation.words import RelocationWords
from bedrock.elf.tls import ThreadControlBlock, TlsDescriptor, TlsModels
from bedrock.generator import TEMPLATES as COMMON_TEMPLATES
from bedrock.generator import Fragment, Lookup
from bedrock.generator.document import ANCHOR, Document, Render
from bedrock.generator.latex import environment
from bedrock.loader.listing import read_listing
from bedrock.term.kind import TERMS

TEMPLATES = Path(__file__).parent / "templates"


def fragments(spec: ElfSpec) -> list[Fragment]:
    words = spec.registry.one(RelocationWords)
    return [
        ANCHOR,
        Fragment(Header, "identification", header.identification),
        Fragment(Header, "fields", header.fields),
        Fragment(Header, "sizes", header.sizes),
        Fragment(RELOCATIONS, "vocabulary", relocation.vocabulary),
        Fragment(RELOCATIONS, "types", lambda render, found: relocation.types(render, found, words)),
        Fragment(RELOCATIONS, "use", lambda render, found: relocation.use(render, found, words)),
        Fragment(DwarfNumbers, "numbers", lambda render, found: dwarf.numbers(render, found, spec)),
        Fragment(EntryPointRules, "rules", loading.entry_point),
        Fragment(SegmentPermissions, "mappings", loading.permissions),
        Fragment(EntryState, "state", loading.entry_state),
        Fragment(SectionFlags, "flags", loading.section_flags),
        Fragment(GlobalOffsetTable, "entries", linking.got),
        Fragment(GlobalOffsetTable, "relaxations", lambda render, found: linking.got_relaxation(render, found, spec)),
        Fragment(PltEntry, "layout", lambda render, found: linking.plt(render, found, spec)),
        Fragment(ProgramProperties, "types", property.types),
        Fragment(ProgramProperties, "bits", property.bits),
        Fragment(ProgramProperties, "values", property.values),
        Fragment(TlsModels, "models", tls.models),
        Fragment(ThreadControlBlock, "slots", tls.tcb),
        Fragment(TlsDescriptor, "slots", tls.descriptor),
        Fragment(TlsDescriptor, "relaxation", lambda render, found: tls.relaxation(render, found, spec)),
        Fragment(CodeModels, "models", code_model.table),
        Fragment(CodeModels, "details", code_model.details),
        Fragment(TERMS, "terms", terms),
    ]


def lookup(spec: ElfSpec) -> Lookup:
    """A path names a declaration, or a collection of the ELF ABI (tagged with its kind)."""
    collections: dict[str, tuple[Any, Any]] = {
        content.path: (content, kind)
        for kind, content in spec.contents.items()
        if isinstance(content, Collection) and content.path is not None
    }

    def find(path: str) -> tuple[Any, Any] | None:
        entity = spec.registry.get(path)
        return (entity, None) if entity is not None else collections.get(path)

    return find


def renderer(spec: ElfSpec, root: Path) -> Render:
    """The ELF ABI's templates, the ISA's (the terminology) and the common ones. The entities are the ELF ABI's own; a
    link to an ISA declaration shows its name, since the document has no anchor for it.
    """
    env = environment([TEMPLATES, ISA_TEMPLATES, COMMON_TEMPLATES])
    return Render(root, env, spec.own(), lookup(spec), fragments(spec))


def reference(spec: ElfSpec, root: Path) -> Document:
    """The chapters in elf/chapters/chapter.yaml order."""
    names = read_listing(root, f"{spec.owner.root}/chapters/chapter.yaml")
    chapters = [[f"{spec.owner.root}/chapters/{name}/chapter.tex"] for name in names]
    return Document("Bedrock ELF ABI", "ELF ABI", chapters)
