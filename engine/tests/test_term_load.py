"""Loading terms. Expected values come from manual chapter 2 (Terminology)."""

from __future__ import annotations

from typing import Any

import pytest
from conftest import Tree

from bedrock.errors import LoadError
from bedrock.term.kind import TERMS


@pytest.fixture
def tree(make_tree: Any) -> Tree:
    return make_tree()


def test_base_terms_follow_chapter_2(spec: Any) -> None:
    terms = spec.base.content(TERMS)
    names = [term.name for term in terms]
    assert len(names) == 62
    assert names[:3] == ["effective address (EA)", "pre-segment virtual address", "linear address"]
    assert names[-1] == "illegal use"
    assert {"physical frame number (PFN)", "Long Call", "SINGLE_STEP", "must be zero"} <= set(names)
    ea = spec.registry.get("isa/terms/effective address (EA)")
    assert ea.definition.startswith("The address value or operand designator produced by an addressing mode")


def test_extension_terms_belong_to_their_extension(spec: Any) -> None:
    fp, vector = spec.extensions.label("FP"), spec.extensions.label("VECTOR")
    assert [term.name for term in fp.content(TERMS)] == [
        "floating-point exception condition",
        "floating-point exception flag",
    ]
    assert [term.name for term in vector.content(TERMS)] == [
        "vector register",
        "predicate register",
        "logical vector lane",
    ]
    assert spec.registry.origin("isa/extensions/VECTOR/terms/vector register") == "isa/extensions/VECTOR"


def test_a_unit_without_terms_loads(spec: Any) -> None:
    assert spec.extensions.label("WAIT").content(TERMS) is None


def test_two_terms_with_one_name_are_rejected(tree: Tree) -> None:
    tree.write("isa/terms/linear_address_again/term.yaml", 'name: "linear address"\ndefinition: "Again."\n')
    tree.append("isa/terms/term.yaml", "linear_address_again")
    with pytest.raises(LoadError, match="linear address"):
        tree.load()


def test_a_term_needs_a_definition(tree: Tree) -> None:
    tree.write("isa/terms/empty/term.yaml", 'name: "empty"\ndefinition: ""\n')
    tree.append("isa/terms/term.yaml", "empty")
    with pytest.raises(LoadError, match="definition"):
        tree.load()
