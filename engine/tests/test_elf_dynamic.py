"""GOT, PLT, TLS models, the TLS descriptor and the thread control block."""

from __future__ import annotations

from pathlib import Path

import pytest
from elf_tree import SPEC, elf_tree, replace

from bedrock.elf.abi import load_elf
from bedrock.elf.document import renderer
from bedrock.elf.linking import GlobalOffsetTable, PltEntry
from bedrock.elf.tls import ThreadControlBlock, TlsDescriptor
from bedrock.errors import LoadError


def test_got_offsets() -> None:
    got = load_elf(SPEC).registry.get("elf/GOT")
    assert isinstance(got, GlobalOffsetTable)
    placed, size = got.layout()
    assert [(slot.name, slot.offset) for slot in placed] == [("_DYNAMIC", 0), ("RESERVED_1", 8), ("RESERVED_2", 16)]
    assert size == 24


def test_got_relaxation_keeps_the_length_and_the_payload() -> None:
    spec = load_elf(SPEC)
    got = spec.registry.get("elf/GOT")
    assert isinstance(got, GlobalOffsetTable)
    for relaxation in got.relaxations:
        original, relaxed = relaxation.relax(spec.registry, "test")
        assert len(relaxed.data) == len(original.data)
        assert [(payload.offset, payload.bits) for payload in relaxed.payloads] == [
            (payload.offset, payload.bits) for payload in original.payloads
        ]


def test_got_relaxation_names_a_missing_relocation(tmp_path: Path) -> None:
    root = elf_tree(tmp_path)
    replace(
        root / "elf/got.yaml",
        "relocation: elf/relocations/R_BEDROCK_PCREL64}",
        "relocation: elf/relocations/R_BEDROCK_PCREL48}",
    )
    with pytest.raises(LoadError, match="R_BEDROCK_PCREL48: no declaration"):
        load_elf(root)


def test_got_relaxation_changes_the_width(tmp_path: Path) -> None:
    root = elf_tree(tmp_path)
    replace(
        root / "elf/got.yaml",
        'relaxed: {assembly: "LEA.Q [PC + disp32s], R0", relocation: elf/relocations/R_BEDROCK_PCREL32S}',
        'relaxed: {assembly: "LEA.Q [PC + disp64], R0", relocation: elf/relocations/R_BEDROCK_PCREL64}',
    )
    with pytest.raises(LoadError, match="32-bit .* 64-bit"):
        load_elf(root)


def test_got_relaxation_changes_the_length(tmp_path: Path) -> None:
    root = elf_tree(tmp_path)
    replace(root / "elf/got.yaml", '"LEA.Q [PC + disp32s], R0"', '"LEN 8, LEA.Q [PC + disp32s], R0"')
    with pytest.raises(LoadError, match="7 bytes .* 8 bytes"):
        load_elf(root)


def test_got_relaxation_without_a_relocation(tmp_path: Path) -> None:
    root = elf_tree(tmp_path)
    replace(
        root / "elf/got.yaml",
        'relaxed: {assembly: "LEA.Q [PC + disp32s], R0", relocation: elf/relocations/R_BEDROCK_PCREL32S}',
        'relaxed: {assembly: "LEA.Q [PC + disp32s], R0"}',
    )
    with pytest.raises(LoadError, match="has no relocation"):
        load_elf(root)


@pytest.mark.parametrize("path", ["elf/TCB", "elf/TLSDESC"])
def test_got_entries_belong_to_the_got_only(path: str) -> None:
    spec = load_elf(SPEC)
    render = renderer(spec, SPEC)
    render.fragment("elf/GOT", "entries", "test")
    with pytest.raises(LoadError, match="has no fragment 'entries'"):
        render.fragment(path, "entries", "test")


def test_plt_entry_layout() -> None:
    spec = load_elf(SPEC)
    plt = spec.registry.get("elf/PLT")
    assert isinstance(plt, PltEntry)
    layout = plt.layout(spec.registry)
    ((offset, _, jump),) = layout.statements
    assert offset == 0
    assert (jump.payloads[0].offset, jump.payloads[0].bits) == (3, 64)
    assert layout.padding_offset + layout.padding_count * len(layout.padding.data) == 32


def test_plt_names_a_relocation_that_is_gone(tmp_path: Path) -> None:
    root = elf_tree(tmp_path)
    file = root / "elf/relocations/gotpcrel64/relocation.yaml"
    replace(file, "name: R_BEDROCK_GOTPCREL64", "name: R_BEDROCK_GOTPCREL")
    replace(file, "notation: gotpcrel64", "notation: gotpcrel")
    with pytest.raises(LoadError, match="R_BEDROCK_GOTPCREL64: no declaration"):
        load_elf(root)


def test_plt_entry_too_short(tmp_path: Path) -> None:
    root = elf_tree(tmp_path)
    replace(root / "elf/plt.yaml", "bytes: 32", "bytes: 8")
    with pytest.raises(LoadError, match="not a whole number of NOP"):
        load_elf(root)


def test_descriptor_offsets_and_relaxation() -> None:
    spec = load_elf(SPEC)
    descriptor = spec.registry.get("elf/TLSDESC")
    assert isinstance(descriptor, TlsDescriptor)
    placed, size = descriptor.layout()
    assert [(slot.name, slot.offset) for slot in placed] == [("function", 0), ("argument", 8)]
    assert size == 16
    for sequence in descriptor.sequences:
        relaxation = sequence.relax(spec.registry, "test")
        assert len(relaxation.relaxed.data) == relaxation.length


def test_relaxed_statement_longer_than_the_sequence(tmp_path: Path) -> None:
    root = elf_tree(tmp_path)
    replace(
        root / "elf/tlsdesc.yaml",
        'relaxed: {assembly: "MOV.Q imm32s, R0", relocation: elf/relocations/R_BEDROCK_TLS_OFFSET32S}',
        'relaxed: {assembly: "MOV.Q imm64, R0", relocation: elf/relocations/R_BEDROCK_TLS_OFFSET64}',
    )
    with pytest.raises(LoadError, match="no form of MOV encodes it"):
        load_elf(root)


def test_tls_model_names_a_missing_relocation(tmp_path: Path) -> None:
    root = elf_tree(tmp_path)
    replace(root / "elf/tls.yaml", "R_BEDROCK_TLS_OFFSET64]", "R_BEDROCK_TLS_OFFSET16]")
    with pytest.raises(LoadError, match="TLS_OFFSET16: no declaration"):
        load_elf(root)


def test_thread_control_block_offsets() -> None:
    tcb = load_elf(SPEC).registry.get("elf/TCB")
    assert isinstance(tcb, ThreadControlBlock)
    placed, size = tcb.layout()
    assert [(slot.name, slot.offset) for slot in placed] == [("self", 0), ("reserved", 8)]
    assert size == 16


def test_thread_control_block_names_a_slot_twice(tmp_path: Path) -> None:
    root = elf_tree(tmp_path)
    replace(root / "elf/tcb.yaml", "  reserved:", "  self:")
    with pytest.raises(LoadError, match="duplicate key"):
        load_elf(root)
