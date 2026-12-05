"""The ELF ABI as a specification: its chapters, its terms and its references into the ISA."""

from __future__ import annotations

from collections.abc import Callable

import pytest

from bedrock.declaration.error import LoadError
from bedrock.declaration.path import Path
from bedrock.elf.specification import ElfAbi
from bedrock.register import Register


def test_chapter_order(elf: ElfAbi) -> None:
    # elf-abi/document: Relocations follows Sections and Symbols and precedes Dynamic Linking.
    slugs = [chapter.slug for chapter in elf.chapters]
    assert slugs.index("sections_and_symbols") + 1 == slugs.index("relocations")
    assert slugs.index("relocations") + 1 == slugs.index("dynamic_linking")


def test_terms_are_the_elf_terms_in_name_order(elf: ElfAbi) -> None:
    names = [term.name for term in elf.terms()]
    assert "pre-segment virtual address" in names
    assert all(str(term.path).startswith("elf/terms/") for term in elf.terms())
    assert names == sorted(names, key=str.casefold)


def test_own_declarations_exclude_the_isa(elf: ElfAbi) -> None:
    own = elf.own()
    assert Path.parse("elf/relocations/R_BEDROCK_ABS64") in own
    assert Path.parse("isa/registers/SEGMENT/GS0") not in own
    assert isinstance(elf.get(Path.parse("isa/registers/SEGMENT/GS0")), Register)


def test_reference_to_a_missing_isa_declaration(changed: Callable[..., ElfAbi]) -> None:
    with pytest.raises(LoadError, match="unresolved reference isa/registers/SEGMENT/GS9"):
        changed(("elf/entry_state.yaml", "isa/registers/SEGMENT/GS0", "isa/registers/SEGMENT/GS9"))
