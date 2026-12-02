"""The declaration kinds of the ELF ABI, in load order."""

from __future__ import annotations

from typing import Any

from bedrock.elf.dwarf import DWARF
from bedrock.elf.header import HEADER
from bedrock.elf.relocation.kind import RELOCATIONS
from bedrock.loader.kind import Kind
from bedrock.term.kind import TERMS

KINDS: tuple[Kind[Any, Any], ...] = (HEADER, RELOCATIONS, DWARF, TERMS)
