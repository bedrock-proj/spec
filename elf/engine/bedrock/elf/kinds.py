"""The declaration kinds of the ELF ABI, in load order."""

from __future__ import annotations

from typing import Any

from bedrock.elf.code_model import CODE_MODELS
from bedrock.elf.dwarf import DWARF
from bedrock.elf.header import HEADER
from bedrock.elf.linking import GOT, PLT
from bedrock.elf.loading import ENTRY_POINT, ENTRY_STATE, SECTION_FLAGS, SEGMENT_PERMISSIONS
from bedrock.elf.property import PROPERTIES
from bedrock.elf.relocation.kind import RELOCATIONS
from bedrock.elf.relocation.words import RELOCATION_WORDS
from bedrock.elf.tls import TCB, TLS_DESCRIPTOR, TLS_MODELS
from bedrock.loader.kind import Kind
from bedrock.term.kind import TERMS

KINDS: tuple[Kind[Any, Any], ...] = (
    HEADER,
    ENTRY_POINT,
    SEGMENT_PERMISSIONS,
    ENTRY_STATE,
    SECTION_FLAGS,
    PROPERTIES,
    RELOCATION_WORDS,
    RELOCATIONS,
    GOT,
    PLT,
    TLS_MODELS,
    TCB,
    TLS_DESCRIPTOR,
    CODE_MODELS,
    DWARF,
    TERMS,
)
