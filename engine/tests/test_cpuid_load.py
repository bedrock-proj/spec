"""Loading CPUID declarations. Expected values come from manual Tables 16-3 through 16-20."""

from __future__ import annotations

import pytest
from conftest import MakeTree, Tree

from bedrock.cpuid.kind import CPUID_CLASSES, CPUID_INDICES
from bedrock.errors import LoadError
from bedrock.isa import IsaSpec
from bedrock.value_set import ValueRange

CLASSES = "isa/cpuid/classes"


def test_classes_and_leaves_follow_table_16_3(spec: IsaSpec) -> None:
    classes = spec.base.content(CPUID_CLASSES)
    assert [(item.name, item.value) for item in classes] == [("BASE", 0), ("EXTENSION", 1), ("IMPLEMENTATION", 2)]
    leaves = [(leaf.name, leaf.leaf) for item in classes for leaf in item.leaves]
    assert leaves == [
        ("BASE_IDENTITY", 0),
        ("BASE_INSTRUCTIONS", 1),
        ("EXTENSION_DIRECTORY", 0),
        ("IMPLEMENTATION_DIRECTORY", 0),
        ("CACHE_TOPOLOGY", 1),
        ("PERFORMANCE_COUNTERS", 2),
        ("ADDRESS_WIDTHS", 3),
        ("ACCESS_ATOMICITY", 4),
        ("TIMEBASE", 5),
        ("DEBUG_TRIGGERS", 6),
    ]
    descriptors = spec.registry.get("isa/cpuid/classes/IMPLEMENTATION/CACHE_TOPOLOGY/DESCRIPTORS")
    assert (descriptors.index.start, descriptors.index.end) == (2, 0xFFFF)
    assert [(field.name, descriptors.layout.run(letter).lsb) for letter, field in descriptors.fields.labelled()][
        :2
    ] == [
        ("TYPE", 0),
        ("LEVEL", 2),
    ]


def test_extension_indices_are_in_its_own_leaf(spec: IsaSpec) -> None:
    flag = spec.registry.get("isa/extensions/FP/cpuid/indices/FEATURES#FP16_CONVERT")
    assert flag.kind == "predicate"
    directory = spec.registry.get("isa/cpuid/classes/EXTENSION/EXTENSION_DIRECTORY")
    assert directory.discovery_leaves()[spec.extensions.label("FP").availability.path] == 1
    assert spec.extensions.label("WAIT").content(CPUID_INDICES) is None


@pytest.fixture
def tree(make_tree: MakeTree) -> Tree:
    return make_tree()


PRESENT = """\
name: {name}
index: {index}
description: test
layout: "{layout}"
fields:
  P: {{name: PRESENT, kind: predicate, description: test}}
"""


def test_extension_discovery_leaves_are_generated(tree: Tree) -> None:
    tree.write(f"{CLASSES}/extension/leaves/leaf.yaml", "- directory\n- fp\n")
    tree.write(f"{CLASSES}/extension/leaves/fp/leaf.yaml", "name: FP_FEATURES\nleaf: 1\ndescription: test\n")
    with pytest.raises(LoadError, match="isa/extensions/FP discovery leaf"):
        tree.load()


def test_predicate_is_one_bit(tree: Tree) -> None:
    path = f"{CLASSES}/implementation/leaves/performance_counters/indices/cycle/index.yaml"
    tree.write(path, PRESENT.format(name="CYCLE", index=1, layout="_" * 62 + "PP"))
    with pytest.raises(LoadError, match="a predicate is one bit"):
        tree.load()


def test_index_ranges_do_not_overlap(tree: Tree) -> None:
    path = f"{CLASSES}/implementation/leaves/cache_topology/indices/maintenance/index.yaml"
    tree.write(path, PRESENT.format(name="MAINTENANCE", index=2, layout="_" * 63 + "P"))
    with pytest.raises(LoadError, match="key 0x2..0xffff .* conflicts with 0x2 at .*/MAINTENANCE"):
        tree.load()


def test_what_a_tbd_declaration_holds_is_tbd(tree: Tree) -> None:
    descriptors = "isa/cpuid/classes/implementation/leaves/cache_topology/indices/descriptors/index.yaml"
    tree.replace(descriptors, "prose: [semantics]\n", "prose: [semantics]\ntbd: true\n")
    spec = tree.load()
    leaf = "isa/cpuid/classes/IMPLEMENTATION/CACHE_TOPOLOGY"
    assert spec.registry.get(f"{leaf}/DESCRIPTORS#LEVEL").tbd
    assert not spec.registry.get(f"{leaf}/MAINTENANCE#MAINTENANCE_GRANULE_BYTES").tbd


def test_a_fixed_value_fits_its_field(tree: Tree) -> None:
    identity = f"{CLASSES}/base/leaves/identity/indices/identity/index.yaml"
    tree.replace(identity, "ARCHITECTURE_ID, kind: number, value: 0,", "ARCHITECTURE_ID, kind: number, value: 0x10000,")
    with pytest.raises(LoadError, match="ARCHITECTURE_ID: value 65536 does not fit in 16 bits"):
        tree.load()


def test_a_range_without_an_end_runs_to_the_largest_value_of_its_field(spec: IsaSpec) -> None:
    # SLOT_COUNT declares {start: 4} in 16 bits and LEVEL {start: 1} in 4 bits; PABITS declares both ends.
    leaves = "isa/cpuid/classes/IMPLEMENTATION"
    for index, field, start, end in [
        (f"{leaves}/DEBUG_TRIGGERS/PARAMETERS", "SLOT_COUNT", 4, 0xFFFF),
        (f"{leaves}/CACHE_TOPOLOGY/DESCRIPTORS", "LEVEL", 1, 15),
        (f"{leaves}/ADDRESS_WIDTHS/PARAMETERS", "PABITS", 32, 56),
    ]:
        values = spec.registry.get(index).values(spec.registry.get(f"{index}#{field}"))
        assert values == ValueRange(start=start, end=end)


ADDRESS_WIDTHS = f"{CLASSES}/implementation/leaves/address_widths/indices/parameters/index.yaml"


@pytest.mark.parametrize("written", ["{start: 32, end: 64}", "{start: 64}"])
def test_a_range_fits_its_field(tree: Tree, written: str) -> None:
    tree.replace(ADDRESS_WIDTHS, "range: {start: 32, end: 56}", f"range: {written}")
    with pytest.raises(LoadError, match=r"PABITS: the range does not fit in 6 bits \(0 through 63\)"):
        tree.load()


def test_value_fits_its_field(tree: Tree) -> None:
    descriptors = f"{CLASSES}/implementation/leaves/cache_topology/indices/descriptors"
    tree.replace(f"{descriptors}/type.yaml", "{value: 3, name: UNIFIED", "{value: 4, name: UNIFIED")
    with pytest.raises(LoadError, match=r"UNIFIED: value 4 does not fit .*DESCRIPTORS.*TYPE \(2 bits\)"):
        tree.load()
