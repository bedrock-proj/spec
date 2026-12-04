"""Debug triggers and the remaining declared layouts. Expected values come from manual Figure 15-1, Table 15-1,
15.2, Figure 16-2, 6 and 6.1.2.
"""

from __future__ import annotations

import pytest
from conftest import MakeTree, Tree

from bedrock.cpuid.leaf import InformationLeaf, RootLeaf
from bedrock.cpuid.leaf.extension_directory import ExtensionDirectoryLeaf
from bedrock.errors import LoadError
from bedrock.instruction.kind import INSTRUCTIONS
from bedrock.isa import IsaSpec


def test_trigger_slot_words_follow_table_15_1(spec: IsaSpec) -> None:
    slot = spec.registry.get("isa/debug/TRIGGER_SLOT")
    assert [(word.name, word.bank) for word in slot.words] == [("CONFIG", 0), ("LOW", 1), ("HIGH", 2)]
    config = slot.words.label("CONFIG")
    assert [(field.name, config.layout.run(letter).lsb) for letter, field in config.fields.labelled()] == [
        ("VALID", 0),
        ("MATCH_EXECUTE", 1),
        ("MATCH_READ", 2),
        ("MATCH_WRITE", 3),
        ("MATCH_USER", 4),
        ("MATCH_SUPERVISOR", 5),
    ]
    assert slot.words.label("LOW").layout is None


def test_dtrsel_selects_a_slot_and_a_bank(spec: IsaSpec) -> None:
    dtrsel = spec.registry.get("isa/control_registers/DTRSEL")
    layout = dtrsel.bit_layout.layout
    runs = {field.name: (layout.run(letter).msb, layout.run(letter).lsb) for letter, field in dtrsel.fields.labelled()}
    assert runs == {"BANK": (17, 16), "SLOT": (15, 0)}
    assert layout.reserved_mask == ((1 << 64) - 1) & ~((1 << 18) - 1)


def test_two_trigger_words_have_different_banks(make_tree: MakeTree) -> None:
    tree: Tree = make_tree()
    tree.replace("isa/debug/trigger_slot.yaml", "bank: 2", "bank: 1")
    with pytest.raises(LoadError, match="HIGH"):
        tree.load()


def test_cpuid_headers_follow_figure_16_2() -> None:
    def runs(leaf: type) -> list[tuple[str, int, int]]:
        return [(field.name, field.msb, field.lsb) for field in leaf.header]

    assert runs(RootLeaf) == [("MAX_CLASS", 63, 32), ("MAX_LEAF", 31, 16), ("MAX_INDEX", 15, 0)]
    assert runs(ExtensionDirectoryLeaf) == [("MAX_LEAF", 31, 16), ("MAX_INDEX", 15, 0)]
    assert runs(InformationLeaf) == [("MAX_INDEX", 15, 0)]


def test_profiles_name_their_update_amounts(spec: IsaSpec) -> None:
    updates = {
        name: (profile.update.base.name, profile.update.index.name)
        for name, profile in [
            ("EA", spec.registry.get("isa/EA")),
            ("FEA", spec.registry.get("isa/extensions/FP/FEA")),
            ("VEA", spec.registry.get("isa/extensions/VECTOR/VEA")),
        ]
    }
    assert updates == {"EA": ("scale", "one"), "FEA": ("scale", "one"), "VEA": ("vlen_bytes", "element_count")}


def test_an_update_amount_is_one_the_unit_sees(make_tree: MakeTree) -> None:
    tree: Tree = make_tree()
    tree.replace("isa/ea/ea.yaml", "update: {base: scale, index: one}", "update: {base: vlen_bytes, index: one}")
    with pytest.raises(LoadError, match="(?s)isa/ea/ea.yaml: .*update.base.*update amount 'vlen_bytes' is not one of"):
        tree.load()


def test_an_excluded_compact_form_is_not_an_allowed_value(spec: IsaSpec) -> None:
    add = spec.base.content(INSTRUCTIONS).label("ADD")
    form = next(form for form in add.forms if any(operand.kind == "ea" for operand in form.operands()))
    letter, dst = next((letter, operand) for letter, operand in form.fields.labelled() if operand.kind == "ea")
    immediate = spec.registry.get("isa/EA/IMM")
    excluded = {value for pattern in immediate.bit_patterns() for value in pattern.values_in(6, 0)}
    allowed = dst.field_values(letter, 7, add.path)
    assert excluded and allowed is not None and not excluded & allowed and len(allowed) == 128 - len(excluded)
