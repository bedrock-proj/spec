"""The ELF ABI specification (`ElfAbi`): its declarations under elf/, loaded on top of the ISA whose declarations they
point at by path (D3, D10).
"""

from __future__ import annotations

from pathlib import Path as FsPath
from typing import Any

from bedrock.assembler import Assembler
from bedrock.chapter import Chapter, load_chapters
from bedrock.declaration.collection import Collection
from bedrock.declaration.entity import Entity
from bedrock.declaration.key import Name
from bedrock.declaration.kind import Kind
from bedrock.declaration.path import Path
from bedrock.declaration.specification import Spec, load_directory, load_file, resolve_references
from bedrock.elf.code_models import CODE_MODELS
from bedrock.elf.dwarf import DWARF
from bedrock.elf.entry.point import ENTRY_POINT
from bedrock.elf.entry.state import ENTRY_STATE
from bedrock.elf.got import GOT
from bedrock.elf.header import HEADER
from bedrock.elf.plt import PLT
from bedrock.elf.properties import PROPERTIES
from bedrock.elf.record import WordRecord
from bedrock.elf.relocation import RELOCATIONS, Relocation, check_relocations
from bedrock.elf.relocation.naming import RELOCATION_NAMING, RelocationNaming
from bedrock.elf.section_flags import SECTION_FLAGS
from bedrock.elf.segment_permissions import SEGMENT_PERMISSIONS
from bedrock.elf.tls.control_block import TCB
from bedrock.elf.tls.descriptor import TLS_DESCRIPTOR
from bedrock.elf.tls.family import TLS_FAMILIES
from bedrock.elf.words import WORDS, ElfWords
from bedrock.specification import Isa
from bedrock.term import TERMS, Term, in_name_order

# The directory of the ELF ABI declarations under the spec root, and the path of the specification.
DIRECTORY = "elf"


class ElfAbi(Spec):
    """The ELF ABI over isa. Its entities are its own declarations and those of isa, which its declarations point at."""

    def __init__(self, root: FsPath, isa: Isa) -> None:
        super().__init__(root, Path.parse(DIRECTORY))
        self.isa = isa
        self.entities.update(isa.entities)
        self.chapters: Collection[Name, Chapter] = load_chapters(root, DIRECTORY, self.root_path)

    def own(self) -> frozenset[Path]:
        """The paths of the ELF ABI's own declarations."""
        return frozenset(path for path, entity in self.entities.items() if entity.owner_path == self.root_path)

    @property
    def relocations(self) -> Collection[Any, Relocation]:
        """The relocations in elf/relocations/relocation.yaml order."""
        return self.collections[self.root_path.child(RELOCATIONS.collection_segment())]

    @property
    def words(self) -> ElfWords:
        """The sentences of the ELF ABI document."""
        return self.one(ElfWords)

    def terms(self) -> tuple[Term, ...]:
        """The terms that the ELF ABI defines, in name order (Terminology chapter)."""
        return in_name_order(self.all_own(Term))

    def all_own[E: Entity](self, kind: type[E]) -> tuple[E, ...]:
        """The ELF ABI's own declarations of kind."""
        return tuple(entity for entity in self.all(kind) if entity.owner_path == self.root_path)


# The declaration files that hold one declaration each, in load order.
FILES: tuple[Kind[Any], ...] = (
    HEADER,
    ENTRY_POINT,
    SEGMENT_PERMISSIONS,
    ENTRY_STATE,
    SECTION_FLAGS,
    PROPERTIES,
    RELOCATION_NAMING,
    GOT,
    PLT,
    TLS_FAMILIES,
    TCB,
    TLS_DESCRIPTOR,
    CODE_MODELS,
    DWARF,
    WORDS,
)


def load_elf(root: FsPath, isa: Isa) -> ElfAbi:
    """Load the ELF ABI declarations under root over isa, resolve their references and check them."""
    elf = ElfAbi(root, isa)
    for kind in FILES:
        load_file(elf, kind, DIRECTORY, elf.root_path)
    load_directory(elf, RELOCATIONS, DIRECTORY, elf.root_path)
    load_directory(elf, TERMS, DIRECTORY, elf.root_path)
    for record in elf.all_own(WordRecord):
        record.register_slots(elf)
    elf.one(CODE_MODELS.model).register_models(elf)
    resolve_references(elf)
    _check(elf)
    return elf


def _check(elf: ElfAbi) -> None:
    """The checks that need resolved references: the record slots, the places of the relocations, the ISA declarations
    that the loading and property declarations name, and the encodings of the instruction statements (U-283).
    """
    isa = elf.isa
    for record in elf.all_own(WordRecord):
        record.check_slots(elf, isa.slot_bytes)
    check_relocations(elf.relocations, isa, elf.one(RelocationNaming))
    elf.one(SEGMENT_PERMISSIONS.model).check(isa)
    elf.one(PROPERTIES.model).check(isa)
    elf.one(DWARF.model).check(isa)
    assembler = Assembler(isa)
    elf.one(GOT.model).check(assembler)
    elf.one(PLT.model).check(assembler)
    elf.one(TLS_DESCRIPTOR.model).check(assembler)
