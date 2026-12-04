"""Loading the condition-code table and condition operands. Expected values come from manual Table 9-1 and SETcc."""

from __future__ import annotations

import pytest
from conftest import MakeTree, Tree

from bedrock.errors import LoadError
from bedrock.isa import IsaSpec
from bedrock.operand_table.kind import CONDITION_CODE


def test_condition_codes_follow_table_9_1(spec: IsaSpec) -> None:
    table = spec.base.content(CONDITION_CODE)
    assert table.path == "isa/CONDITION_CODE" and table.width == 4
    assert [(row.name, row.value) for row in table.rows][:4] == [("T", 0), ("F", 1), ("EQ", 2), ("NE", 3)]
    assert spec.registry.get("isa/CONDITION_CODE#UGE").aliases == ["NC"]


def test_setcc_allows_every_condition_but_t_and_f(spec: IsaSpec) -> None:
    setcc = spec.registry.get("isa/instructions/SETcc")
    form = setcc.forms[0]
    key = form.opcode_key(form.variants[0], "SETcc")
    assert key.allowed["c"] == frozenset(range(2, 16))


@pytest.fixture
def tree(make_tree: MakeTree) -> Tree:
    return make_tree(instructions=["setcc"])


def test_alias_does_not_repeat_a_name(tree: Tree) -> None:
    tree.replace("isa/condition_code.yaml", "aliases: [NZ]", "aliases: [EQ]")
    with pytest.raises(LoadError, match="isa/CONDITION_CODE names"):
        tree.load()


def test_constraint_names_are_in_the_table(tree: Tree) -> None:
    tree.replace("isa/instructions/setcc/instruction.yaml", "allowed: [{start: 0x2, end: 0xf}]", "allowed: [EQ, XX]")
    with pytest.raises(LoadError, match="cc names XX, which is not in its table"):
        tree.load()


def test_condition_field_holds_the_table(tree: Tree) -> None:
    tree.replace("isa/instructions/setcc/instruction.yaml", '"100000ccccrrrr"', '"1000000cccrrrr"')
    with pytest.raises(LoadError, match="field c is 3 bits; isa/CONDITION_CODE needs 4"):
        tree.load()
