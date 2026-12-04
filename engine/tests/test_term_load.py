"""Loading terms. Expected values come from manual chapter 2 (Terminology)."""

from __future__ import annotations

import pytest
from conftest import MakeTree, Tree

from bedrock.errors import LoadError
from bedrock.isa import IsaSpec
from bedrock.term.kind import TERMS


@pytest.fixture
def tree(make_tree: MakeTree) -> Tree:
    return make_tree()


def test_base_terms_are_concepts_from_outside_the_document(spec: IsaSpec) -> None:
    names = [term.name for term in spec.base.content(TERMS)]
    assert len(names) == 16
    assert {"logical processor", "architectural state", "opcode", "must be zero", "illegal use"} <= set(names)
    assert not {"effective address (EA)", "long call", "SINGLE_STEP", "Rn register"} & set(names)
    processor = spec.registry.get("isa/terms/LOGICAL_PROCESSOR")
    assert processor.definition.startswith("An architecturally independent execution context")


def test_extension_terms_belong_to_their_extension(spec: IsaSpec) -> None:
    fp = spec.extensions.label("FP")
    assert [term.name for term in fp.content(TERMS)] == ["floating-point exception condition"]
    assert spec.registry.origin("isa/extensions/FP/terms/FLOATING_POINT_EXCEPTION_CONDITION") == "isa/extensions/FP"


def test_a_unit_without_terms_loads(spec: IsaSpec) -> None:
    assert spec.extensions.label("WAIT").content(TERMS) is None
    assert spec.extensions.label("VECTOR").content(TERMS) is None


def test_two_terms_with_one_name_are_rejected(tree: Tree) -> None:
    tree.write("isa/terms/thread_again/term.yaml", 'name: "thread"\ndefinition: "Again."\n')
    tree.append("isa/terms/term.yaml", "thread_again")
    with pytest.raises(LoadError, match="thread"):
        tree.load()


def test_a_term_needs_a_definition(tree: Tree) -> None:
    tree.write("isa/terms/empty/term.yaml", 'name: "empty"\ndefinition: ""\n')
    tree.append("isa/terms/term.yaml", "empty")
    with pytest.raises(LoadError, match="definition"):
        tree.load()


def test_a_name_in_words_needs_an_identifier(tree: Tree) -> None:
    tree.write("isa/terms/two_words/term.yaml", 'name: "two words"\ndefinition: "A term."\n')
    tree.append("isa/terms/term.yaml", "two_words")
    with pytest.raises(LoadError, match="'two words' is not an identifier, so the declaration needs an identifier"):
        tree.load()
