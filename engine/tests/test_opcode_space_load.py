"""The opcode-space table: the length its framing encodes and the events decode raises (manual 5.1, 5.2)."""

from __future__ import annotations

import pytest
from conftest import MakeTree, Tree

from bedrock.errors import LoadError
from bedrock.isa import IsaSpec

TABLE = "isa/opcode_space.yaml"


@pytest.fixture
def tree(make_tree: MakeTree) -> Tree:
    return make_tree()


def test_extended_spaces_encode_their_length(spec: IsaSpec) -> None:
    table = spec.registry.get("isa/OPCODE_SPACE")
    lengths = {space.name: (space.bytes, table.extended(space)) for space in table.spaces}
    assert lengths["EXTRASHORT"] == (1, False) and lengths["SHORT"] == (2, False)
    assert lengths["MEDIUM"] == (3, True) and lengths["XXLONG"] == (6, True)
    assert table.max_length == 17
    assert table.length.invalid == [15]
    assert table.truncated_event.get().name == "TRUNCATED_INSTRUCTION"


def test_an_opcode_space_fits_the_longest_length(tree: Tree) -> None:
    tree.replace(TABLE, "    bits: 42\n", "    bits: 138\n")
    with pytest.raises(LoadError, match="XXLONG: 18 bytes exceed the longest encoded length 17"):
        tree.load()


def test_one_opcode_space_table(tree: Tree) -> None:
    tree.write("isa/extensions/fp/opcode_space.yaml", (tree.root / TABLE).read_text())
    with pytest.raises(LoadError, match="isa/OPCODE_SPACE, isa/extensions/FP/OPCODE_SPACE: "):
        tree.load()


def test_the_length_field_is_a_letter_of_a_framing(tree: Tree) -> None:
    tree.replace(TABLE, "length: {field: L,", "length: {field: M,")
    with pytest.raises(LoadError, match="(?s)isa/opcode_space.yaml: .*length field M is a letter of no framing"):
        tree.load()
