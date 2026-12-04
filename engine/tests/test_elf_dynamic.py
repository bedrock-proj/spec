"""GOT, PLT, program properties, TLS models, the TLS descriptor and the thread control block."""

from __future__ import annotations

from pathlib import Path

import pytest
from conftest import ElfTree, replace

from bedrock.elf.abi import ElfSpec
from bedrock.elf.document import renderer
from bedrock.elf.linking import GlobalOffsetTable, PltEntry
from bedrock.elf.property import ProgramProperties
from bedrock.elf.tls import ThreadControlBlock, TlsDescriptor
from bedrock.errors import LoadError


def test_got_offsets(elf_spec: ElfSpec) -> None:
    got = elf_spec.registry.get("elf/GOT")
    assert isinstance(got, GlobalOffsetTable)
    placed, size = got.layout()
    assert [(slot.name, slot.offset) for slot in placed] == [("_DYNAMIC", 0), ("RESERVED_1", 8), ("RESERVED_2", 16)]
    assert size == 24


def test_got_relaxation_keeps_the_length_and_the_payload(elf_spec: ElfSpec) -> None:
    spec = elf_spec
    got = spec.registry.get("elf/GOT")
    assert isinstance(got, GlobalOffsetTable)
    for relaxation in got.relaxations:
        original, relaxed = relaxation.relax(spec.owner.assembler, "test")
        assert len(relaxed.data) == len(original.data)
        assert [(payload.offset, payload.bits) for payload in relaxed.payloads] == [
            (payload.offset, payload.bits) for payload in original.payloads
        ]


def test_got_relaxation_names_a_missing_relocation(elf_tree: ElfTree) -> None:
    root = elf_tree.root
    replace(
        root / "elf/got.yaml",
        "relocation: elf/relocations/R_BEDROCK_PCREL64}",
        "relocation: elf/relocations/R_BEDROCK_PCREL48}",
    )
    with pytest.raises(LoadError, match="R_BEDROCK_PCREL48: no declaration"):
        elf_tree.load()


def test_got_relaxation_changes_the_width(elf_tree: ElfTree) -> None:
    root = elf_tree.root
    replace(
        root / "elf/got.yaml",
        'relaxed: {assembly: "LEA.Q [PC + symbol@pcrel32s], R0", relocation: elf/relocations/R_BEDROCK_PCREL32S}',
        'relaxed: {assembly: "LEA.Q [PC + symbol@pcrel64], R0", relocation: elf/relocations/R_BEDROCK_PCREL64}',
    )
    with pytest.raises(LoadError, match="32-bit .* 64-bit"):
        elf_tree.load()


def test_got_relaxation_changes_the_length(elf_tree: ElfTree) -> None:
    root = elf_tree.root
    replace(root / "elf/got.yaml", '"LEA.Q [PC + symbol@pcrel32s], R0"', '"LEN 8, LEA.Q [PC + symbol@pcrel32s], R0"')
    with pytest.raises(LoadError, match="7 bytes .* 8 bytes"):
        elf_tree.load()


def test_got_relaxation_without_a_relocation(elf_tree: ElfTree) -> None:
    root = elf_tree.root
    replace(
        root / "elf/got.yaml",
        'relaxed: {assembly: "LEA.Q [PC + symbol@pcrel32s], R0", relocation: elf/relocations/R_BEDROCK_PCREL32S}',
        'relaxed: {assembly: "LEA.Q [PC + symbol@pcrel32s], R0"}',
    )
    with pytest.raises(LoadError, match="has no relocation"):
        elf_tree.load()


@pytest.mark.parametrize("path", ["elf/TCB", "elf/TLSDESC"])
def test_got_entries_belong_to_the_got_only(path: str, elf_spec: ElfSpec, spec_root: Path) -> None:
    spec = elf_spec
    render = renderer(spec, spec_root)
    render.fragment("elf/GOT", "entries", "test")
    with pytest.raises(LoadError, match="has no fragment 'entries'"):
        render.fragment(path, "entries", "test")


def test_plt_forms_fill_the_entry(elf_spec: ElfSpec) -> None:
    spec = elf_spec
    plt = spec.registry.get("elf/PLT")
    assert isinstance(plt, PltEntry)
    placed = {}
    for form in plt.forms:
        layout = plt.layout(spec.owner.assembler, form)
        assert layout.padding_offset + layout.padding_count * len(layout.padding.data) == 32
        placed[form.name] = [
            (offset, statement.assembly, [(payload.offset, payload.bits) for payload in encoded.payloads])
            for offset, statement, encoded in layout.statements
        ]
    assert placed == {
        "default": [(0, "JMP.Q [PC + function@gotpcrel64]", [(3, 64)])],
        "CFI": [(0, "CFILAND", []), (1, "JMP.Q [PC + function@gotpcrel64]", [(3, 64)])],
    }


def test_plt_statement_whose_notation_is_not_its_relocation(elf_tree: ElfTree) -> None:
    root = elf_tree.root
    replace(
        root / "elf/plt.yaml",
        'statements:\n      - {assembly: "JMP.Q [PC + function@gotpcrel64]"',
        'statements:\n      - {assembly: "JMP.Q [PC + function@pcrel64]"',
    )
    with pytest.raises(LoadError, match="@pcrel64, but its relocation R_BEDROCK_GOTPCREL64 is @gotpcrel64"):
        elf_tree.load()


def test_plt_form_longer_than_the_entry(elf_tree: ElfTree) -> None:
    root = elf_tree.root
    replace(root / "elf/plt.yaml", "bytes: 32", "bytes: 11")
    with pytest.raises(LoadError, match="CFI form: -1 bytes after the statements"):
        elf_tree.load()


def test_plt_names_a_relocation_that_is_gone(elf_tree: ElfTree) -> None:
    root = elf_tree.root
    file = root / "elf/relocations/gotpcrel64/relocation.yaml"
    replace(file, "name: R_BEDROCK_GOTPCREL64", "name: R_BEDROCK_GOTPCREL")
    replace(file, "notation: gotpcrel64", "notation: gotpcrel")
    with pytest.raises(LoadError, match="R_BEDROCK_GOTPCREL64: no declaration"):
        elf_tree.load()


def test_plt_entry_too_short(elf_tree: ElfTree) -> None:
    root = elf_tree.root
    replace(root / "elf/plt.yaml", "bytes: 32", "bytes: 8")
    with pytest.raises(LoadError, match="not a whole number of NOP"):
        elf_tree.load()


def test_program_property_bits_follow_the_declaration_order(elf_spec: ElfSpec) -> None:
    properties = elf_spec.registry.get("elf/PROPERTIES")
    assert isinstance(properties, ProgramProperties)
    numbered = {
        prop.name: [(number, bit.name) for number, bit in enumerate(bit_set.bits)]
        for bit_set in properties.bit_sets
        for prop in bit_set.properties
    }
    assert numbered["GNU_PROPERTY_BEDROCK_FEATURE_1_AND"] == [(0, "GNU_PROPERTY_BEDROCK_FEATURE_1_CFI")]
    assert numbered["GNU_PROPERTY_BEDROCK_ISA_1_NEEDED"][5] == (5, "GNU_PROPERTY_BEDROCK_ISA_1_CFI")
    assert numbered["GNU_PROPERTY_BEDROCK_ISA_1_USED"] == numbered["GNU_PROPERTY_BEDROCK_ISA_1_NEEDED"]


@pytest.mark.parametrize("value", ["0xbfffffff", "0xe0000000"])
def test_program_property_type_outside_the_processor_range(value: str, elf_tree: ElfTree) -> None:
    root = elf_tree.root
    replace(root / "elf/properties.yaml", "type: 0xc0000002", f"type: {value}")
    with pytest.raises(LoadError, match="outside GNU_PROPERTY_LOPROC"):
        elf_tree.load()


def test_two_program_properties_with_one_type(elf_tree: ElfTree) -> None:
    root = elf_tree.root
    replace(root / "elf/properties.yaml", "type: 0xc0000002", "type: 0xc0000000")
    with pytest.raises(LoadError, match="share the type 0xc0000000"):
        elf_tree.load()


def test_property_of_values_merges_only_by_equal(elf_tree: ElfTree) -> None:
    root = elf_tree.root
    replace(root / "elf/properties.yaml", "type: 0xc0000003, merge: equal", "type: 0xc0000003, merge: and")
    with pytest.raises(LoadError, match="a property of values merges by equal"):
        elf_tree.load()


def test_property_of_bits_does_not_merge_by_equal(elf_tree: ElfTree) -> None:
    root = elf_tree.root
    replace(root / "elf/properties.yaml", "type: 0xc0000000, merge: and", "type: 0xc0000000, merge: equal")
    with pytest.raises(LoadError, match="a property of bits merges by and, or or or_and"):
        elf_tree.load()


def test_two_property_values_with_one_value(elf_tree: ElfTree) -> None:
    root = elf_tree.root
    replace(root / "elf/properties.yaml", "CONTINUATION_PROTECTED, value: 1", "CONTINUATION_PROTECTED, value: 0")
    with pytest.raises(LoadError, match="share the value 0"):
        elf_tree.load()


def test_program_property_bit_names_a_missing_extension(elf_tree: ElfTree) -> None:
    root = elf_tree.root
    replace(root / "elf/properties.yaml", "extension: isa/extensions/WAIT}", "extension: isa/extensions/AWAIT}")
    with pytest.raises(LoadError, match="isa/extensions/AWAIT: no declaration"):
        elf_tree.load()


def test_two_program_property_bits_with_one_name(elf_tree: ElfTree) -> None:
    root = elf_tree.root
    replace(
        root / "elf/properties.yaml",
        "{name: GNU_PROPERTY_BEDROCK_ISA_1_WAIT,",
        "{name: GNU_PROPERTY_BEDROCK_ISA_1_FP,",
    )
    with pytest.raises(LoadError, match="GNU_PROPERTY_BEDROCK_ISA_1_FP has two entries"):
        elf_tree.load()


def test_two_program_property_bits_with_one_extension(elf_tree: ElfTree) -> None:
    root = elf_tree.root
    replace(root / "elf/properties.yaml", "extension: isa/extensions/WAIT}", "extension: isa/extensions/FP}")
    with pytest.raises(LoadError, match="isa/extensions/FP has two bits"):
        elf_tree.load()


def test_program_property_bits_miss_an_extension(elf_tree: ElfTree) -> None:
    root = elf_tree.root
    replace(
        root / "elf/properties.yaml",
        "      - {name: GNU_PROPERTY_BEDROCK_ISA_1_WAIT, extension: isa/extensions/WAIT}\n",
        "",
    )
    with pytest.raises(LoadError, match="isa/extensions/WAIT has no bit"):
        elf_tree.load()


def test_descriptor_offsets_and_relaxation(elf_spec: ElfSpec) -> None:
    spec = elf_spec
    descriptor = spec.registry.get("elf/TLSDESC")
    assert isinstance(descriptor, TlsDescriptor)
    placed, size = descriptor.layout()
    assert [(slot.name, slot.offset) for slot in placed] == [("function", 0), ("argument", 8)]
    assert size == 16
    for sequence in descriptor.sequences:
        relaxation = sequence.relax(spec.owner.assembler, "test")
        assert len(relaxation.relaxed.data) == relaxation.length


def test_relaxed_statement_longer_than_the_sequence(elf_tree: ElfTree) -> None:
    root = elf_tree.root
    replace(
        root / "elf/tlsdesc.yaml",
        '"MOV.Q variable@tls_offset32s, R0", relocation: elf/relocations/R_BEDROCK_TLS_OFFSET32S}',
        '"MOV.Q variable@tls_offset64, R0", relocation: elf/relocations/R_BEDROCK_TLS_OFFSET64}',
    )
    with pytest.raises(LoadError, match="LEN 10, MOV.Q variable@tls_offset64, R0.: no encoding takes it"):
        elf_tree.load()


def test_tls_model_names_a_missing_relocation(elf_tree: ElfTree) -> None:
    root = elf_tree.root
    replace(root / "elf/tls.yaml", "R_BEDROCK_TLS_OFFSET64]", "R_BEDROCK_TLS_OFFSET16]")
    with pytest.raises(LoadError, match="TLS_OFFSET16: no declaration"):
        elf_tree.load()


def test_thread_control_block_offsets(elf_spec: ElfSpec) -> None:
    tcb = elf_spec.registry.get("elf/TCB")
    assert isinstance(tcb, ThreadControlBlock)
    placed, size = tcb.layout()
    assert [(slot.name, slot.offset) for slot in placed] == [("self", 0), ("reserved", 8)]
    assert size == 16


def test_thread_control_block_names_a_slot_twice(elf_tree: ElfTree) -> None:
    root = elf_tree.root
    replace(root / "elf/tcb.yaml", "  reserved:", "  self:")
    with pytest.raises(LoadError, match="duplicate key"):
        elf_tree.load()
