"""Loading the page-table hierarchy. Expected values come from manual 7.2 through 7.5 and Tables 7-2, 7-3, 7-4, 10-1."""

from __future__ import annotations

import pytest
from conftest import MakeTree, Tree

from bedrock.errors import LoadError
from bedrock.isa import IsaSpec
from bedrock.page_table.kind import PAGE_TABLE

FILE = "isa/page_table/page_table.yaml"


@pytest.fixture
def tree(make_tree: MakeTree) -> Tree:
    return make_tree()


def test_formats_differ_only_in_their_root(spec: IsaSpec) -> None:
    table = spec.base.content(PAGE_TABLE)
    assert table.path == "isa/PAGE_TABLE"
    la45, la56 = table.formats
    assert [(level.name, level.entries, level.table_bytes, level.leaf_offset_bits) for level in table.levels(la45)] == [
        ("L3", 2048, 16384, 34),
        ("L2", 2048, 16384, 23),
        ("L1", 512, 4096, 14),
    ]
    assert [(level.name, level.leaf_bytes) for level in table.levels(la56)] == [
        ("L4", 32 << 40),
        ("L3", 16 << 30),
        ("L2", 8 << 20),
        ("L1", 16 << 10),
    ]
    assert (table.sign_bit(la45), table.sign_bit(la56)) == (44, 55)
    assert la45.selector.get() is spec.registry.get("isa/control_registers/PTCR/TT#LA45")
    assert spec.registry.get("isa/PAGE_TABLE#LA56") is la56


def test_descriptors_follow_tables_7_2_and_7_4(spec: IsaSpec) -> None:
    leaf = spec.registry.get("isa/PAGE_TABLE#LEAF")
    assert (leaf.layout.run("F").msb, leaf.layout.run("F").lsb, leaf.layout.run("M").lsb) == (55, 14, 2)
    pointer = spec.registry.get("isa/PAGE_TABLE#TABLE")
    assert (pointer.layout.run("N").msb, pointer.layout.run("N").lsb, pointer.layout.run("R").lsb) == (55, 12, 2)
    # U-238: SW is in bits 11..10 of both layouts, and CP is in bits 13..12 of a leaf.
    runs = {
        field.path: (descriptor.layout.run(letter).msb, descriptor.layout.run(letter).lsb)
        for descriptor in (leaf, pointer)
        for letter, field in descriptor.fields.labelled()
    }
    assert runs["isa/PAGE_TABLE#LEAF.SW"] == runs["isa/PAGE_TABLE#TABLE.SW"] == (11, 10)
    assert runs["isa/PAGE_TABLE#LEAF.CP"] == (13, 12)
    am = spec.registry.get("isa/PAGE_TABLE#LEAF.AM").values.get()
    assert am.path == "isa/PAGE_TABLE/AM" and am.values["RX"] == 0b100 and am.values["MMIO_RW"] == 0b111
    assert spec.registry.get("isa/PAGE_TABLE/CP").values["WRITE_COMBINING"] == 3


def test_root_is_an_index_field(tree: Tree) -> None:
    tree.replace(FILE, "root: L3", "root: OFFSET")
    with pytest.raises(LoadError, match="LA45: root OFFSET is not an index field"):
        tree.load()


def test_every_tt_value_has_a_format(tree: Tree) -> None:
    tree.replace(FILE, "PTCR/TT#LA56", "PTCR/TT#LA45")
    with pytest.raises(LoadError, match="another format also has selector"):
        tree.load()


def test_linear_address_ends_with_the_offset(tree: Tree) -> None:
    tree.replace(FILE, "kind: offset", "kind: index")
    with pytest.raises(LoadError, match="a sign field, index fields and an offset field"):
        tree.load()


def test_descriptor_is_64_bits(tree: Tree) -> None:
    tree.replace(FILE, 'layout: "________F', 'layout: "_______F')
    with pytest.raises(LoadError, match="isa/PAGE_TABLE#LEAF: a descriptor has a 64-bit layout"):
        tree.load()


def test_value_fits_its_field(tree: Tree) -> None:
    tree.replace("isa/page_table/cp.yaml", "{value: 3, name: WRITE_COMBINING", "{value: 4, name: WRITE_COMBINING")
    with pytest.raises(LoadError, match="value 4 does not fit isa/PAGE_TABLE#LEAF.CP \\(2 bits\\)"):
        tree.load()


def test_tt_value_without_a_format(tree: Tree) -> None:
    text = (tree.root / FILE).read_text()
    start = text.index("  LA56:\n")
    tree.write(FILE, text[:start] + text[text.index("descriptors:\n") :])
    with pytest.raises(LoadError, match="PTCR/TT#LA56: no paging format has this selector"):
        tree.load()


def test_walk_reads_the_fields_the_descriptors_name(spec: IsaSpec) -> None:
    # Manual 7.5: a leaf gives the page frame in PFN, a table pointer the next table object in NEXT_TABLE, and the
    # layout selector T is 0 in a leaf and 1 in a table pointer; PTCR.ROOT_PAGE gives the root table object.
    table = spec.base.content(PAGE_TABLE)
    leaf, pointer = table.leaf(), table.table_pointer()
    assert (leaf.path, leaf.frame.get().path) == ("isa/PAGE_TABLE#LEAF", "isa/PAGE_TABLE#LEAF.PFN")
    assert pointer.next_table.get().path == "isa/PAGE_TABLE#TABLE.NEXT_TABLE"
    assert [(d.selector.field.get().path, d.selector.value) for d in (leaf, pointer)] == [
        ("isa/PAGE_TABLE#LEAF.T", 0),
        ("isa/PAGE_TABLE#TABLE.T", 1),
    ]
    assert table.root.get() is spec.registry.get("isa/control_registers/PTCR#ROOT_PAGE")


def test_frame_names_a_field_of_its_layout(tree: Tree) -> None:
    tree.replace(FILE, "frame: PFN", "frame: NEXT_TABLE")
    with pytest.raises(LoadError, match="no field NEXT_TABLE"):
        tree.load()


def test_frame_starts_at_the_l1_offset_width(tree: Tree) -> None:
    tree.replace(FILE, "frame: PFN", "frame: CP")
    with pytest.raises(LoadError, match="LEAF: the frame starts at bit 12, not at the L1 leaf offset width 14"):
        tree.load()


def test_selectors_tell_the_layouts_apart(tree: Tree) -> None:
    tree.replace(FILE, "selector: {field: T, value: 1}", "selector: {field: T, value: 0}")
    with pytest.raises(LoadError, match="selector T = 0 also picks isa/PAGE_TABLE#LEAF"):
        tree.load()
