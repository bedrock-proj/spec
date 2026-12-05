"""The PLT entry (elf-abi/dynamic-linking, U-162, U-283)."""

from __future__ import annotations

from collections.abc import Callable

import pytest

from bedrock.declaration.error import LoadError
from bedrock.declaration.path import Path
from bedrock.elf.plt import PltEntry
from bedrock.elf.specification import ElfAbi

FILE = "elf/plt.yaml"


def test_forms_fill_the_entry(elf: ElfAbi) -> None:
    plt = elf.require(Path.parse("elf/PLT"), PltEntry)
    placed = {}
    for form in plt.forms:
        layout = form.layout
        assert layout.offset + layout.count * len(layout.padding.data) == plt.bytes_ == 32
        placed[form.name] = [
            (
                statement.offset,
                statement.statement.assembly,
                [(p.offset, p.bytes, p.addend) for p in statement.payloads],
            )
            for statement in layout.statements
        ]
    # The disp64 field of JMP.Q [PC + disp64] follows its 3 bytes of opcode; its addend is its offset in the
    # instruction (Relocations chapter, Expression Model).
    assert placed == {
        "default": [(0, "JMP.Q [PC + function@gotpcrel64]", [(3, 8, 3)])],
        "CFI": [(0, "CFILAND", []), (1, "JMP.Q [PC + function@gotpcrel64]", [(4, 8, 3)])],
    }


def test_opcode_is_the_bytes_before_the_payload(elf: ElfAbi) -> None:
    jump = elf.require(Path.parse("elf/PLT"), PltEntry).forms[0].layout.statements[0]
    assert jump.opcode == jump.statement.encoded.data[:3]


def test_statement_whose_notation_is_not_its_relocation(changed: Callable[..., ElfAbi]) -> None:
    with pytest.raises(LoadError, match="@pcrel64, but its relocation R_BEDROCK_GOTPCREL64 is @gotpcrel64"):
        changed(
            (
                FILE,
                'statements:\n      - {assembly: "JMP.Q [PC + function@gotpcrel64]"',
                'statements:\n      - {assembly: "JMP.Q [PC + function@pcrel64]"',
            )
        )


def test_form_longer_than_the_entry(changed: Callable[..., ElfAbi]) -> None:
    with pytest.raises(LoadError, match="CFI form: -1 bytes after the statements"):
        changed((FILE, "bytes: 32", "bytes: 11"))


def test_entry_shorter_than_a_form(changed: Callable[..., ElfAbi]) -> None:
    with pytest.raises(LoadError, match="not a whole number of NOP"):
        changed((FILE, "bytes: 32", "bytes: 8"))


def test_names_a_relocation_that_is_gone(changed: Callable[..., ElfAbi]) -> None:
    file = "elf/relocations/gotpcrel64/relocation.yaml"
    with pytest.raises(LoadError, match="unresolved reference elf/relocations/R_BEDROCK_GOTPCREL64"):
        changed(
            (file, "name: R_BEDROCK_GOTPCREL64", "name: R_BEDROCK_GOTPCREL"),
            (file, "notation: gotpcrel64", "notation: gotpcrel"),
        )
