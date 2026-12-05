"""The global offset table: its reserved entries and the GOT relaxations (elf-abi/dynamic-linking, U-161, U-283)."""

from __future__ import annotations

from collections.abc import Callable

import pytest

from bedrock.declaration.error import LoadError
from bedrock.declaration.path import Path
from bedrock.elf.got import GlobalOffsetTable
from bedrock.elf.specification import ElfAbi

FILE = "elf/got.yaml"
RELAXED = 'relaxed: {assembly: "LEA.Q [PC + symbol@pcrel32s], R0", relocation: elf/relocations/R_BEDROCK_PCREL32S}'


def test_reserved_entries_and_their_offsets(elf: ElfAbi) -> None:
    # elf-abi/dynamic-linking: entry 0 is _DYNAMIC, entries 1 and 2 are 0, and entry 2 is at 0x10.
    got = elf.require(Path.parse("elf/GOT"), GlobalOffsetTable)
    assert [(row.number, row.offset, row.slot.name) for row in got.rows()] == [
        (0, 0x00, "_DYNAMIC"),
        (1, 0x08, "reserved"),
        (2, 0x10, "reserved"),
    ]
    assert got.size() == 24


def test_relaxation_keeps_the_length_and_the_payload(elf: ElfAbi) -> None:
    for relaxation in elf.require(Path.parse("elf/GOT"), GlobalOffsetTable).relaxations:
        original, relaxed = relaxation.original.encoded, relaxation.relaxed.encoded
        assert relaxation.length == len(original.data) == len(relaxed.data)
        assert [(p.offset, p.bits) for p in relaxed.payloads] == [(p.offset, p.bits) for p in original.payloads]


def test_relaxation_names_a_missing_relocation(changed: Callable[..., ElfAbi]) -> None:
    with pytest.raises(LoadError, match="unresolved reference elf/relocations/R_BEDROCK_PCREL48"):
        changed(
            (FILE, "relocation: elf/relocations/R_BEDROCK_PCREL64}", "relocation: elf/relocations/R_BEDROCK_PCREL48}")
        )


def test_relaxation_changes_the_width(changed: Callable[..., ElfAbi]) -> None:
    with pytest.raises(LoadError, match="32-bit field, but .* 64-bit field"):
        changed(
            (
                FILE,
                RELAXED,
                'relaxed: {assembly: "LEA.Q [PC + symbol@pcrel64], R0", relocation: elf/relocations/R_BEDROCK_PCREL64}',
            )
        )


def test_relaxation_changes_the_length(changed: Callable[..., ElfAbi]) -> None:
    with pytest.raises(LoadError, match="7 bytes .* 8 bytes"):
        changed((FILE, '"LEA.Q [PC + symbol@pcrel32s], R0"', '"LEN 8, LEA.Q [PC + symbol@pcrel32s], R0"'))


def test_relaxation_without_a_relocation(changed: Callable[..., ElfAbi]) -> None:
    with pytest.raises(LoadError, match="has no relocation"):
        changed(
            (
                FILE,
                RELAXED,
                'relaxed: {assembly: "LEA.Q [PC + symbol@pcrel32s], R0"}',
            )
        )
