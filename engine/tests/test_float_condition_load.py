"""Loading FP's condition table. Expected relations and NaN signaling come from the IEEE 754 comparison predicates."""

from __future__ import annotations

import pytest
from conftest import MakeTree, Tree

from bedrock.errors import LoadError
from bedrock.isa import IsaSpec


def test_a_condition_is_true_in_the_relations_of_its_set_bits(spec: IsaSpec) -> None:
    table = spec.registry.get("isa/extensions/FP/FLOAT_CONDITION")
    conditions = {row.name: row for row in table.rows}
    relations = {name: [relation.name for relation in table.relations(row)] for name, row in conditions.items()}
    assert relations["LT"] == ["LESS"]
    assert relations["NE"] == ["GREATER", "LESS", "UNORDERED"]
    assert relations["UGE"] == ["GREATER", "EQUAL", "UNORDERED"]


def test_only_ordering_conditions_signal_on_a_quiet_nan(spec: IsaSpec) -> None:
    table = spec.registry.get("isa/extensions/FP/FLOAT_CONDITION")
    signaling = {row.name for row in table.rows if table.signals_on_quiet_nan(row)}
    assert signaling == {"GT", "GE", "LT", "LE", "UGT", "UGE", "ULT", "ULE"}


def test_a_condition_value_has_four_bits(make_tree: MakeTree) -> None:
    tree: Tree = make_tree()
    tree.replace("isa/extensions/fp/float_condition.yaml", "value: 0b1111, name: T", "value: 0b10000, name: T")
    with pytest.raises(LoadError, match="a floating-point condition value has 4 bits"):
        tree.load()


def test_the_layout_gives_the_bit_of_each_relation(make_tree: MakeTree) -> None:
    tree: Tree = make_tree()
    tree.replace("isa/extensions/fp/float_condition.yaml", 'layout: "uleg"', 'layout: "ugle"')
    table = tree.load().registry.get("isa/extensions/FP/FLOAT_CONDITION")
    lt = next(row for row in table.rows if row.name == "LT")
    assert [relation.name for relation in table.relations(lt)] == ["GREATER"]


def test_a_relation_is_one_bit(make_tree: MakeTree) -> None:
    tree: Tree = make_tree()
    tree.replace("isa/extensions/fp/float_condition.yaml", 'layout: "uleg"', 'layout: "uueg"')
    tree.replace(
        "isa/extensions/fp/float_condition.yaml", '  l: {name: LESS, ordering: true, description: "Less than."}\n', ""
    )
    with pytest.raises(LoadError, match="UNORDERED: a relation is one bit"):
        tree.load()
