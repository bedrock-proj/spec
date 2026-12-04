"""What an instruction form requires and how its mnemonic is spelled. Expected values come from manual 9.1
(Table 9-1), 16.6 (Figure 16-4), 16.7 and the SETcc, CRC32, FCVTH and VFADD entries.
"""

from __future__ import annotations

from typing import Any

import pytest
from conftest import MakeTree, Tree

from bedrock.errors import LoadError
from bedrock.instruction.kind import INSTRUCTIONS
from bedrock.isa import IsaSpec

FP16_CONVERT = "isa/extensions/FP/cpuid/indices/FEATURES#FP16_CONVERT"
DIRECTORY = "isa/cpuid/classes/EXTENSION/EXTENSION_DIRECTORY/FEATURES"


def requirements(unit: Any, name: str) -> list[str]:
    form = next(iter(unit.content(INSTRUCTIONS).label(name).forms))
    return [field.path for field in form.requirements]


def test_requirements_add_the_availability_bits_of_the_unit_and_its_dependencies(spec: IsaSpec) -> None:
    assert requirements(spec.base, "ADD") == []
    assert requirements(spec.base, "CRC32") == ["isa/cpuid/classes/BASE/BASE_INSTRUCTIONS/FEATURES#CRC"]
    assert requirements(spec.extensions.label("FP"), "FCVTH") == [f"{DIRECTORY}#FP", FP16_CONVERT]
    assert requirements(spec.extensions.label("VECTORFP"), "VFDIV") == [
        f"{DIRECTORY}#VECTORFP",
        f"{DIRECTORY}#VECTOR",
        f"{DIRECTORY}#FP",
    ]


def test_required_cpuid_does_not_name_an_availability_bit(make_tree: MakeTree) -> None:
    tree: Tree = make_tree(["fcvth"])
    tree.replace("isa/extensions/fp/instructions/fcvth/instruction.yaml", FP16_CONVERT, f"{DIRECTORY}#FP")
    with pytest.raises(LoadError, match="is an availability bit, which the loader adds"):
        tree.load()


def test_condition_mnemonics_spell_each_allowed_condition(spec: IsaSpec) -> None:
    setcc = spec.base.content(INSTRUCTIONS).label("SETcc")
    spellings = list(setcc.spellings(next(iter(setcc.forms)), setcc.path))
    assert spellings[:4] == ["SETEQ", "SETZ", "SETNE", "SETNZ"]
    assert spellings[-1] == "SETGT" and "SETT" not in spellings and "SETF" not in spellings
    add = spec.base.content(INSTRUCTIONS).label("ADD")
    assert list(add.spellings(next(iter(add.forms)), add.path)) == ["ADD"]


def test_an_alias_spells_the_mnemonic_with_one_condition(spec: IsaSpec) -> None:
    repcc = spec.base.content(INSTRUCTIONS).label("REPcc")
    spellings = list(repcc.spellings(next(iter(repcc.forms)), repcc.path))
    assert "REPT" in spellings and "REPNE" in spellings and spellings[-1] == "REP"


def test_an_alias_names_a_condition_its_operand_allows(make_tree: MakeTree) -> None:
    tree: Tree = make_tree(["repcc"])
    tree.replace("isa/instructions/repcc/instruction.yaml", "{name: REP, value: T}", "{name: REP, value: F}")
    with pytest.raises(LoadError, match="alias REP names F, which cc does not allow"):
        tree.load()


def test_an_alias_is_not_a_generated_spelling(make_tree: MakeTree) -> None:
    tree: Tree = make_tree(["repcc"])
    tree.replace("isa/instructions/repcc/instruction.yaml", "{name: REP, value: T}", "{name: REPEQ, value: T}")
    with pytest.raises(LoadError, match="alias REPEQ is already a spelling of REPcc"):
        tree.load()


def test_an_alias_needs_a_mnemonic_operand(make_tree: MakeTree) -> None:
    tree: Tree = make_tree(["add"])
    tree.replace(
        "isa/instructions/add/instruction.yaml", "name: ADD\n", "name: ADD\naliases: [{name: PLUS, value: T}]\n"
    )
    with pytest.raises(LoadError, match="alias PLUS needs an operand written into the mnemonic"):
        tree.load()


def test_the_lowercase_part_of_a_mnemonic_is_its_condition_operand(make_tree: MakeTree) -> None:
    tree: Tree = make_tree(["setcc"])
    tree.replace("isa/instructions/setcc/instruction.yaml", "name: SETcc", "name: SETCOND")
    with pytest.raises(LoadError, match=r"lowercase part of SETCOND .* \(cc\)"):
        tree.load()


def test_a_mnemonic_without_a_condition_operand_is_uppercase(make_tree: MakeTree) -> None:
    tree: Tree = make_tree(["add"])
    tree.replace("isa/instructions/add/instruction.yaml", "name: ADD", "name: ADDcc")
    with pytest.raises(LoadError, match="lowercase part of ADDcc .*the form has none"):
        tree.load()


def test_a_forbidden_overlap_raises_invalid_operand_relation(spec: IsaSpec) -> None:
    table = spec.registry.get("isa/OPCODE_SPACE")
    assert table.operand_relation_event.get().path == "isa/event/classes/EXCEPTION/INVALID_OPERAND_RELATION"


def test_a_bitfield_sum_stays_below_the_operation_size(spec: IsaSpec) -> None:
    form = next(iter(spec.base.content(INSTRUCTIONS).label("BFEXTU").forms))
    (limit,) = form.sums
    assert [name.get().name for name in limit.operands] == ["lsb", "width"]
    assert limit.below.get() is form.operand("size")


def test_a_sum_adds_immediates(make_tree: MakeTree) -> None:
    tree: Tree = make_tree(["bfextu"])
    tree.replace("isa/instructions/bfextu/instruction.yaml", "operands: [lsb, width]", "operands: [lsb, src]")
    with pytest.raises(LoadError, match="src is not an immediate operand of this form"):
        tree.load()


def test_a_sum_is_below_the_size_operand(make_tree: MakeTree) -> None:
    tree: Tree = make_tree(["bfextu"])
    tree.replace("isa/instructions/bfextu/instruction.yaml", "below: size", "below: width")
    with pytest.raises(LoadError, match="width is not the size operand of this form"):
        tree.load()


def test_an_ea_operand_names_a_profile_of_a_unit_the_form_uses(make_tree: MakeTree) -> None:
    tree: Tree = make_tree(["add"])
    tree.replace(
        "isa/instructions/add/instruction.yaml",
        "{name: src, kind: ea, profile: isa/EA,",
        "{name: src, kind: ea, profile: isa/extensions/FP/FEA,",
    )
    with pytest.raises(LoadError, match="isa/extensions/FP/FEA belongs to FP, which BASE does not depend on"):
        tree.load()
