"""Loading FPTRANSA accuracy contracts. Expected values come from manual 16.10, Table 16-10 and the FSINA entry."""

from __future__ import annotations

import re

import pytest
from conftest import MakeTree, Tree

from bedrock.errors import LoadError
from bedrock.isa import IsaSpec

FSINA = "isa/extensions/fptransa/instructions/fsina/instruction.yaml"
FCOSA = "isa/extensions/fptransa/instructions/fcosa/instruction.yaml"


@pytest.fixture
def tree(make_tree: MakeTree) -> Tree:
    return make_tree(instructions=["fsina", "fcosa", "add"])


def test_contracts_follow_table_16_10(spec: IsaSpec) -> None:
    fsina = spec.registry.get("isa/extensions/FPTRANSA/instructions/FSINA").accuracy_contract
    assert (fsina.contract_id, fsina.reference) == (1, r"$\sin(x)$ in radians")
    assert fsina.anchor_texts() == [r"$\sin(+0) = +0$", r"$\sin(-0) = -0$"]
    assert spec.registry.get("isa/extensions/FPTRANSA/instructions/FLOG10A").accuracy_contract.contract_id == 19


def test_only_fptransa_instructions_take_a_contract(tree: Tree) -> None:
    text = (tree.root / FSINA).read_text()
    start = text.index("accuracy_contract:")
    after = text.index("\n", start) + 1
    block = text[start : after + re.search(r"^\S", text[after:], re.M).start()]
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


def test_the_properties_of_a_contract_are_declarations_that_read_as_prose(spec: IsaSpec) -> None:
    # U-276: FCOSA declares its symmetry, two monotonic intervals and its range.
    fcosa = spec.registry.get("isa/extensions/FPTRANSA/instructions/FCOSA").accuracy_contract
    assert fcosa.property_texts() == [
        "even",
        r"nondecreasing on $[-\pi/4, 0]$",
        r"nonincreasing on $[0, \pi/4]$",
        r"result is in $[\sqrt{2}/2, 1]$",
    ]


def test_a_contract_value_outside_the_notation_is_rejected(tree: Tree) -> None:
    tree.replace(FCOSA, "{range: '[sqrt(2)/2, 1]'}", "{range: '[sqrt(3)/2, 1]'}")
    with pytest.raises(LoadError, match="is not a contract value"):
        tree.load()


def test_anchor_has_a_result_for_each_notation(make_tree: MakeTree) -> None:
    tree = make_tree(instructions=["fsincosa"])
    fsincosa = "isa/extensions/fptransa/instructions/fsincosa/instruction.yaml"
    tree.replace(fsincosa, "{source: '-0', result: ['-0', '+1']}", "{source: '-0', result: '-0'}")
    with pytest.raises(LoadError, match="contract 4: an anchor needs one result for each notation"):
        tree.load()
