"""Loading CPUID declarations. Expected values come from manual Tables 16-3 through 16-20."""

from __future__ import annotations

import shutil
import textwrap
from pathlib import Path

import pytest

from bedrock.errors import LoadError
from bedrock.isa import load_isa

SPEC = Path(__file__).resolve().parents[2]
CLASSES = "isa/cpuid/classes"


def test_classes_and_leaves_follow_table_16_3() -> None:
    spec = load_isa(SPEC)
    classes = spec.base.content("cpuid").classes
    assert [(item.name, item.value) for item in classes] == [("BASE", 0), ("EXTENSION", 1), ("IMPLEMENTATION", 2)]
    leaves = [(leaf.name, leaf.leaf) for item in classes for leaf in item.leaves]
    assert leaves == [
        ("BASE_IDENTITY", 0),
        ("BASE_INSTRUCTIONS", 1),
        ("BASE_STATE_RECORDS", 2),
        ("EXTENSION_DIRECTORY", 0),
        ("IMPLEMENTATION_DIRECTORY", 0),
        ("CACHE_TOPOLOGY", 1),
        ("PERFORMANCE_COUNTERS", 2),
        ("ADDRESS_WIDTHS", 3),
        ("TIMEBASE", 5),
        ("DEBUG_TRIGGERS", 6),
    ]
    descriptors = spec.registry.get("isa/cpuid/classes/IMPLEMENTATION/leaves/CACHE_TOPOLOGY/indices/DESCRIPTORS")
    assert (descriptors.low, descriptors.high) == (2, 0xFFFF)
    assert [(field.name, descriptors.layout.run(letter).lsb) for letter, field in descriptors.fields.labelled()][
        :2
    ] == [
        ("TYPE", 0),
        ("LEVEL", 2),
    ]


def test_extension_indices_are_in_its_own_leaf() -> None:
    spec = load_isa(SPEC)
    flag = spec.registry.get("isa/extensions/FP/cpuid/indices/FEATURES#FP16_CONVERT")
    assert flag.kind == "predicate"
    assert spec.extensions.label("FP").cpuid.leaf == 1
    assert spec.extensions.label("WAIT").content("cpuid") is None


class Tree:
    def __init__(self, root: Path) -> None:
        self.root = root
        shutil.copytree(SPEC / "isa", root / "isa", ignore=shutil.ignore_patterns("__pycache__"))

    def write(self, relative: str, body: str) -> None:
        path = self.root / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(textwrap.dedent(body))

    def load(self) -> object:
        return load_isa(self.root)


@pytest.fixture
def tree(tmp_path: Path) -> Tree:
    return Tree(tmp_path)


PRESENT = """\
name: {name}
index: {index}
description: test
layout: "{layout}"
fields:
  P: {{name: PRESENT, kind: predicate, description: test}}
"""


def test_extension_directory_indices_are_generated(tree: Tree) -> None:
    leaf = f"{CLASSES}/extension/leaves/directory"
    tree.write(f"{leaf}/indices/index.yaml", "- features\n")
    tree.write(f"{leaf}/indices/features/index.yaml", PRESENT.format(name="FEATURES", index=1, layout="_" * 63 + "P"))
    with pytest.raises(LoadError, match="generated extension directory: key 0x1 .* conflicts with 0x1 at .*/FEATURES"):
        tree.load()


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
    path = f"{CLASSES}/implementation/leaves/performance_counters/indices/ptwalk/index.yaml"
    tree.write(path, PRESENT.format(name="PTWALK", index=4, layout="_" * 63 + "P"))
    with pytest.raises(LoadError, match="key 0x4..0xffff .* conflicts with 0x4 at .*/PTWALK"):
        tree.load()
