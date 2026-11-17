"""Loading FPTRANSA accuracy contracts. Expected values come from manual 16.10, Table 16-10 and the FSINA entry."""

from __future__ import annotations

from typing import Any

import pytest
from conftest import Tree

from bedrock.errors import LoadError

FSINA = "isa/extensions/fptransa/instructions/fsina/instruction.yaml"
FCOSA = "isa/extensions/fptransa/instructions/fcosa/instruction.yaml"


@pytest.fixture
def tree(make_tree: Any) -> Tree:
    return make_tree(instructions=["fsina", "fcosa", "add"])


def test_contracts_follow_table_16_10(spec: Any) -> None:
    fsina = spec.registry.get("isa/extensions/FPTRANSA/instructions/FSINA").accuracy_contract
    assert (fsina.contract_id, fsina.revision, fsina.reference) == (1, 1, r"$\sin(x)$ in radians")
    assert fsina.anchors == [r"$\sin(+0) = +0$", r"$\sin(-0) = -0$"]
    assert spec.registry.get("isa/extensions/FPTRANSA/instructions/FLOG10A").accuracy_contract.contract_id == 19


def test_only_fptransa_instructions_take_a_contract(tree: Tree) -> None:
    block = (tree.root / FSINA).read_text().split("forms:")[0].split("flags:")[1].split("\n", 1)[1]
    tree.replace("isa/instructions/add/instruction.yaml", "forms:\n", block + "forms:\n", 1)
    with pytest.raises(LoadError, match="accuracy_contract\n  Extra inputs are not permitted"):
        tree.load()


def test_fptransa_instruction_needs_its_contract(tree: Tree) -> None:
    text = (tree.root / FSINA).read_text()
    tree.write(FSINA, text[: text.index("accuracy_contract:")] + text[text.index("forms:") :])
    with pytest.raises(LoadError, match="accuracy_contract\n  Field required"):
        tree.load()


def test_contract_ids_do_not_repeat(tree: Tree) -> None:
    tree.replace(FCOSA, "contract_id: 2", "contract_id: 1")
    with pytest.raises(LoadError, match="key 0x1 in isa/extensions/FPTRANSA/cpuid/indices numbers"):
        tree.load()


def test_revision_fits_the_result(tree: Tree) -> None:
    tree.replace(FSINA, "revision: 1", "revision: 256")
    with pytest.raises(LoadError, match="revision 256 does not fit CONTRACT_REVISION \\(8 bits\\)"):
        tree.load()
