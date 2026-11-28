"""fflags: how an instruction of FP or a unit that depends on it accesses FFLAGS."""

from __future__ import annotations

import re
from typing import Any

import pytest
from conftest import Tree

from bedrock.errors import LoadError

FADD = "isa/extensions/fp/instructions/fadd/instruction.yaml"


@pytest.fixture
def tree(make_tree: Any) -> Tree:
    return make_tree(["fadd"])


def _fflags(tree: Tree, line: str) -> None:
    text = (tree.root / FADD).read_text()
    tree.write(FADD, re.sub(r"^fflags:.*\n(?:  .*\n)*", line + "\n", text, count=1, flags=re.M))


def test_fadd_accrues_the_causes_of_an_addition(tree: Tree) -> None:
    fadd = tree.load().registry.get("isa/extensions/FP/instructions/FADD")
    # IEEE 754 7.2-7.6: an addition can signal invalid, overflow, underflow and inexact, never divide by zero.
    effects = {name: effect.value for name, effect in fadd.fflags.write.items()}
    assert effects == {"NV": "accrued", "DZ": "unchanged", "OF": "accrued", "UF": "accrued", "NX": "accrued"}


def test_fflags_names_the_fields_of_fflags(tree: Tree) -> None:
    _fflags(tree, "fflags: {write: {NV: accrued, DZ: unchanged, OF: accrued, UF: accrued, XX: accrued}}")
    with pytest.raises(LoadError, match="fflags write names .* not FFLAGS fields"):
        tree.load()


def test_an_fp_instruction_declares_fflags(tree: Tree) -> None:
    text = (tree.root / FADD).read_text()
    tree.write(FADD, re.sub(r"^fflags:.*\n(?:  .*\n)*", "", text, count=1, flags=re.M))
    with pytest.raises(LoadError, match="fflags\n  Field required"):
        tree.load()


def test_a_base_instruction_takes_no_fflags(make_tree: Any) -> None:
    tree: Tree = make_tree()
    tree.instruction(
        "probe",
        """\
        description: test
        privilege: unprivileged
        flags: {write: {Z: unchanged, N: unchanged, C: unchanged, V: unchanged}}
        fflags: {write: {NV: unchanged, DZ: unchanged, OF: unchanged, UF: unchanged, NX: unchanged}}
        forms:
          - opcode_space: isa/OPCODE_SPACE#SHORT
            variants:
              - {encoding: "00001000000000"}
            syntax_order: []
        """,
    )
    with pytest.raises(LoadError, match="fflags\n  Extra inputs are not permitted"):
        tree.load()


ADDITION = "fflags: {write: {NV: accrued, DZ: unchanged, OF: accrued, UF: accrued, NX: accrued}"
CAUSES = "causes: {NV: invalid, OF: overflow, UF: underflow, NX: inexact}"


def test_each_accrued_field_has_one_cause_line(tree: Tree) -> None:
    _fflags(tree, ADDITION + ", causes: {NV: invalid, OF: overflow, UF: underflow}}")
    with pytest.raises(LoadError, match="fflags causes names \\['NV', 'OF', 'UF'\\]; each accrued field"):
        tree.load()


def test_only_an_accrued_field_has_a_cause_line(tree: Tree) -> None:
    _fflags(tree, ADDITION + ", " + CAUSES[:-1] + ", DZ: never}}")
    with pytest.raises(LoadError, match="fflags causes names \\['DZ', 'NV', 'NX', 'OF', 'UF'\\]"):
        tree.load()


def test_each_computed_field_has_one_rule_line(tree: Tree) -> None:
    _fflags(tree, ADDITION.replace("DZ: unchanged", "DZ: computed") + ", " + CAUSES + "}")
    with pytest.raises(LoadError, match="fflags rules names \\[\\]; each computed field \\['DZ'\\]"):
        tree.load()


def test_a_line_for_each_accrued_and_computed_field_loads(tree: Tree) -> None:
    _fflags(tree, ADDITION.replace("DZ: unchanged", "DZ: computed") + ", " + CAUSES + ", rules: {DZ: bit 1 of src}}")
    fadd = tree.load().registry.get("isa/extensions/FP/instructions/FADD")
    assert fadd.fflags.causes == {"NV": "invalid", "OF": "overflow", "UF": "underflow", "NX": "inexact"}
    assert fadd.fflags.rules == {"DZ": "bit 1 of src"}
