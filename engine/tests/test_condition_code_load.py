"""Loading the condition-code table and condition operands. Expected values come from manual Table 9-1 and SETcc."""

from __future__ import annotations

import shutil
import textwrap
from pathlib import Path

import pytest

from bedrock.errors import LoadError
from bedrock.isa import load_isa

SPEC = Path(__file__).resolve().parents[2]


def test_condition_codes_follow_table_9_1() -> None:
    spec = load_isa(SPEC)
    table = spec.base.content("operand_tables").label("condition_code")
    assert table.path == "isa/condition_code" and table.width == 4
    assert [(row.name, row.value) for row in table.rows][:4] == [("T", 0), ("F", 1), ("EQ", 2), ("NE", 3)]
    assert spec.registry.get("isa/condition_code#UGE").aliases == ["NC"]


def test_setcc_allows_every_condition_but_t_and_f() -> None:
    spec = load_isa(SPEC)
    setcc = spec.registry.get("isa/instructions/SETcc")
    key = setcc.forms[0].opcode_key("SETcc")
    assert key.allowed["c"] == frozenset(range(2, 16))


class Tree:
    def __init__(self, root: Path) -> None:
        self.root = root
        shutil.copytree(SPEC / "isa", root / "isa", ignore=shutil.ignore_patterns("__pycache__"))

    def write(self, relative: str, body: str) -> None:
        (self.root / relative).write_text(textwrap.dedent(body))

    def replace(self, relative: str, old: str, new: str) -> None:
        path = self.root / relative
        text = path.read_text()
        assert old in text
        path.write_text(text.replace(old, new))

    def load(self) -> object:
        return load_isa(self.root)


@pytest.fixture
def tree(tmp_path: Path) -> Tree:
    return Tree(tmp_path)


def test_alias_does_not_repeat_a_name(tree: Tree) -> None:
    tree.replace("isa/condition_code.yaml", "aliases: [NZ]", "aliases: [EQ]")
    with pytest.raises(LoadError, match="isa/condition_code names"):
        tree.load()


def test_constraint_names_are_in_the_table(tree: Tree) -> None:
    tree.replace("isa/instructions/setcc/instruction.yaml", "allowed: [{start: 0x2, end: 0xf}]", "allowed: [EQ, Z]")
    with pytest.raises(LoadError, match="cc names Z, which is not in its table"):
        tree.load()


def test_condition_field_holds_the_table(tree: Tree) -> None:
    tree.replace("isa/instructions/setcc/instruction.yaml", '"100000ccccrrrr"', '"1000000cccrrrr"')
    with pytest.raises(LoadError, match="field c is 3 bits; isa/condition_code needs 4"):
        tree.load()
