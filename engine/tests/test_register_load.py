"""Loading registers. Expected values come from manual sections 3.1 through 3.5 and 14.11."""

from __future__ import annotations

from pathlib import Path
from typing import Any

import pytest
from conftest import Tree

from bedrock.errors import LoadError
from bedrock.isa import read_isa
from bedrock.register.group import RegisterGroup


def test_registers_load_with_manual_layouts(spec: Any) -> None:
    general = spec.registry.get("isa/registers/GENERAL")
    assert [(r.name, r.path, r.encoding) for r in general.members][:2] == [
        ("R0", "isa/registers/GENERAL/R0", 0),
        ("R1", "isa/registers/GENERAL/R1", 1),
    ]
    assert len(general.members) == 16 and general.members[15].description == "General-purpose register 15."

    flags = spec.registry.get("isa/registers/STATE/FLAGS")
    assert flags.layout.width == 16
    assert [(field.name, flags.layout.run(letter).msb) for letter, field in flags.fields.labelled()] == [
        ("Z", 3),
        ("N", 2),
        ("C", 1),
        ("V", 0),
    ]
    status = spec.registry.get("isa/registers/STATE/STATUS")
    assert status.layout.run("D").msb == 9 and status.layout.run("D").lsb == 6
    assert status.reset.warm == 0x10 and spec.registry.get("isa/registers/STATE/STATUS#PM").name == "PM"

    state = spec.registry.get("isa/registers/STATE")
    assert [r.name for r in state.members] == ["FLAGS", "STATUS", "FFLAGS", "FSTATUS", "VSTATUS"]
    assert spec.registry.get("isa/registers/STATE/FSTATUS").layout.run("R").width == 2
    assert len(spec.registry.get("isa/extensions/VECTOR/registers/VECTOR").members) == 32


@pytest.fixture
def tree(make_tree: Any) -> Tree:
    return make_tree()


def test_real_copy_loads(tree: Tree) -> None:
    tree.load()


def test_encoding_repeats_in_a_group(tree: Tree) -> None:
    tree.write("isa/registers/general/register.yaml", "- rn\n- extra\n")
    tree.write("isa/registers/general/extra/register.yaml", "name: EXTRA\ndescription: test\nencoding: 0\n")
    with pytest.raises(LoadError, match="key 0x0 in isa/registers/GENERAL numbers"):
        tree.load()


def test_encoding_fits_the_fields_that_select_the_group(tree: Tree) -> None:
    tree.write(
        "isa/registers/general/rn/register.yaml",
        'name: "R{n}"\narray: {n: {start: 0, end: 16}}\ndescription: test\nencoding: "{n}"\n',
    )
    with pytest.raises(LoadError, match="is 4 bits; R16 encodes as 16"):
        tree.load()


def test_group_that_is_not_encoded_takes_no_encoding(tree: Tree) -> None:
    tree.write("isa/registers/special/sp/register.yaml", "name: SP\ndescription: test\nencoding: 0\n")
    with pytest.raises(LoadError, match="isa/registers/SPECIAL is not encoded"):
        tree.load()


def test_encoded_group_has_registers_with_encodings(tree: Tree) -> None:
    tree.replace("isa/registers/special/group.yaml", "encoded: false", "encoded: true")
    with pytest.raises(LoadError, match="isa/registers/SPECIAL is encoded, so a register of it takes an encoding"):
        tree.load()


def test_register_role_that_no_unit_contributes(tree: Tree) -> None:
    tree.replace("isa/registers/special/pc/register.yaml", "role: program_counter", "role: counter")
    with pytest.raises(LoadError, match="register role 'counter' is not one of"):
        tree.load()


def test_width_rule_comes_from_a_unit_it_depends_on(tree: Tree) -> None:
    tree.write(
        "isa/registers/special/group.yaml", "name: SPECIAL\ndescription: test\nwidth: MAX_VLEN\nencoded: false\n"
    )
    with pytest.raises(LoadError, match="BASE width rule .MAX_VLEN. is not one of"):
        tree.load()


def test_a_read_group_has_the_width_rule_that_its_width_names(spec_root: Path) -> None:
    # read_isa stops before the checks; the statement command reads the spec that way.
    groups = read_isa(spec_root).registry.all(RegisterGroup)
    rules = {group.width: group.rule for group in groups if group.bits is None}
    assert sorted(rules) == ["MAX_VLEN", "MAX_VLEN/8"]
    assert all(rule is not None and rule.name == width for width, rule in rules.items())


def test_max_vlen_takes_the_values_of_its_cpuid_field(spec: Any) -> None:
    # goal U: MAX_VLEN is a power of two from 64 through 2048 bits, and MAX_VLEN_LOG2_QUADWORDS is 0 through 5.
    vector = spec.registry.get("isa/extensions/VECTOR/registers/VECTOR")
    predicate = spec.registry.get("isa/extensions/VECTOR/registers/PREDICATE")
    assert vector.rule.values(spec.registry) == (64, 128, 256, 512, 1024, 2048)
    assert [predicate.rule.bits(value) for value in predicate.rule.values(spec.registry)] == [8, 16, 32, 64, 128, 256]


def test_max_vlen_needs_the_range_of_its_cpuid_field(tree: Tree) -> None:
    tree.replace("isa/extensions/vector/cpuid/indices/parameters/index.yaml", " range: {start: 0, end: 5},", "")
    with pytest.raises(LoadError, match="MAX_VLEN_LOG2_QUADWORDS is not a CPUID field with a range of values"):
        tree.load()


def test_max_vlen_reads_the_field_its_declaration_names(tree: Tree) -> None:
    tree.replace(
        "isa/extensions/vector/max_vlen.yaml",
        "isa/extensions/VECTOR/cpuid/indices/PARAMETERS#MAX_VLEN_LOG2_QUADWORDS",
        "isa/cpuid/classes/BASE/BASE_IDENTITY/IDENTITY#ARCHITECTURE_ID",
    )
    with pytest.raises(LoadError, match="ARCHITECTURE_ID is not a CPUID field with a range of values"):
        tree.load()


def test_register_names_are_unique_across_units(tree: Tree) -> None:
    tree.write("isa/extensions/fp/registers/float/register.yaml", "- fn\n- r0\n")
    tree.write("isa/extensions/fp/registers/float/r0/register.yaml", "name: R0\ndescription: test\nencoding: 0\n")
    with pytest.raises(LoadError, match="key R0 in RegisterName"):
        tree.load()


def test_layout_width_is_the_group_width(tree: Tree) -> None:
    tree.write(
        "isa/registers/state/flags/register.yaml",
        """\
        name: FLAGS
        description: test
        layout: "___ZNCV"
        fields:
          Z: {name: Z, description: z}
          N: {name: N, description: n}
          C: {name: C, description: c}
          V: {name: V, description: v}
        """,
    )
    with pytest.raises(LoadError, match="layout is 7 bits; isa/registers/STATE registers are 16"):
        tree.load()


def test_layout_letters_match_fields(tree: Tree) -> None:
    tree.write(
        "isa/registers/state/flags/register.yaml",
        """\
        name: FLAGS
        description: test
        layout: "____________ZNCV"
        fields:
          Z: {name: Z, description: z}
        """,
    )
    with pytest.raises(LoadError, match="do not match field letters"):
        tree.load()


def test_a_register_another_unit_adds_belongs_to_that_unit(spec: Any) -> None:
    """FP adds FP_STATE_MODIFIED to the base HIDDEN group through a member directory of its own."""
    hidden = spec.registry.get("isa/registers/HIDDEN")
    added = spec.registry.get("isa/registers/HIDDEN/FP_STATE_MODIFIED")
    assert added in list(hidden.members)
    assert spec.registry.origin(added.path) == "isa/extensions/FP"
    assert added.source_file == "isa/extensions/fp/registers/hidden/fp_state_modified/register.yaml"


def test_the_group_holds_a_register_another_unit_adds(spec: Any) -> None:
    """The holder of FP_STATE_MODIFIED is the base HIDDEN group, not FP, the unit that declares it (U-108)."""
    added = spec.registry.get("isa/registers/HIDDEN/FP_STATE_MODIFIED")
    assert spec.registry.parent(added, RegisterGroup) is spec.registry.get("isa/registers/HIDDEN")


def test_added_registers_follow_the_target_group(tree: Tree) -> None:
    tree.write("isa/extensions/wait/registers/register.yaml", "- special\n")
    tree.write("isa/extensions/wait/registers/special/group.yaml", "name: SPECIAL\naugments: isa/registers/SPECIAL\n")
    tree.write("isa/extensions/wait/registers/special/register.yaml", "- extra\n")
    tree.write(
        "isa/extensions/wait/registers/special/extra/register.yaml", "name: EXTRA\ndescription: t\nencoding: 1\n"
    )
    with pytest.raises(LoadError, match="isa/registers/SPECIAL is not encoded"):
        tree.load()


def test_augment_only_into_units_it_depends_on(tree: Tree) -> None:
    tree.write("isa/extensions/vector/registers/register.yaml", "- vector\n- predicate\n- float\n")
    tree.write(
        "isa/extensions/vector/registers/float/group.yaml", "name: FLOAT\naugments: isa/extensions/FP/registers/FLOAT\n"
    )
    tree.write("isa/extensions/vector/registers/float/register.yaml", "- f16\n")
    tree.write(
        "isa/extensions/vector/registers/float/f16/register.yaml", "name: F16\ndescription: test\nencoding: 16\n"
    )
    with pytest.raises(LoadError, match="belongs to FP, which VECTOR does not depend on"):
        tree.load()


def test_fixed_register_operand_points_at_a_register(make_tree: Any) -> None:
    tree = make_tree(instructions=["add"])
    tree.replace(
        "isa/instructions/add/instruction.yaml",
        "register: isa/registers/SPECIAL/SP",
        "register: isa/registers/SPECIAL",
        1,
    )
    with pytest.raises(LoadError, match="isa/registers/SPECIAL: expected Register, found RegisterGroup"):
        tree.load()


def test_reset_from_another_register(tree: Tree) -> None:
    tree.write(
        "isa/registers/special/sp/register.yaml",
        "name: SP\ndescription: test\nreset: {warm: preserve, cold: {from: isa/registers/GENERAL/R0}}\n",
    )
    spec = tree.load()
    reset = spec.registry.get("isa/registers/SPECIAL/SP").reset
    assert reset.warm == "preserve" and reset.cold.source.get().name == "R0"


def test_register_operands_point_at_their_group(spec: Any) -> None:
    fadd = spec.registry.get("isa/extensions/FP/instructions/FADD").forms[0]
    assert fadd.fields.label("s").group.get() is spec.registry.get("isa/extensions/FP/registers/FLOAT")
    add = spec.registry.get("isa/instructions/ADD").forms
    assert add[1].fields.label("s").group.get().path == "isa/registers/GENERAL"
    assert add[0].fixed.label("dst").target.get().name == "SP"
    assert spec.registry.get("isa/extensions/VECTOR/registers/VECTOR").width == "MAX_VLEN"


def test_array_name_needs_the_index(tree: Tree) -> None:
    tree.write("isa/registers/general/rn/register.yaml", "name: R\narray: {n: {start: 0, end: 1}}\ndescription: test\n")
    with pytest.raises(LoadError, match="needs \\{n\\}"):
        tree.load()


def test_array_member_cannot_take_the_path_of_another_member(tree: Tree) -> None:
    tree.write("isa/registers/general/register.yaml", "- rn\n- r3\n")
    tree.write("isa/registers/general/r3/register.yaml", "name: R3\ndescription: test\nencoding: 3\n")
    with pytest.raises(LoadError, match="isa/registers/GENERAL/R3: a declaration with this path already exists"):
        tree.load()


def test_segment_group_has_an_unselectable_cs(spec: Any) -> None:
    segment = spec.registry.get("isa/registers/SEGMENT")
    assert [(r.name, r.encoding) for r in segment.members][:4] == [("CS", None), ("DS", 0), ("SS", 1), ("XS", 2)]


def test_cs_resets_to_a_window_over_every_offset(spec: Any) -> None:
    # U-237: CS resets to base 0 with E = 63, M = 127 and B = 0; the other segment registers reset to 0 (disabled).
    cs, ds = spec.registry.get("isa/registers/SEGMENT/CS"), spec.registry.get("isa/registers/SEGMENT/DS")
    assert (cs.reset.warm, cs.reset.cold) == (0x0000000000003FFE, 0x0000000000003FFE)
    assert (ds.reset.warm, ds.reset.cold) == (0, 0)


def test_segment_registers_share_the_segment_format(spec: Any) -> None:
    segment = spec.registry.get("isa/registers/formats/SEGMENT")
    assert [
        (field.name, segment.layout.run(letter).msb, segment.layout.run(letter).lsb)
        for letter, field in segment.fields.labelled()
    ] == [
        ("BASE_PAGE", 63, 14),
        ("E", 13, 8),
        ("M", 7, 1),
        ("B", 0, 0),
    ]
    assert spec.registry.get("isa/registers/SEGMENT/DS").bit_layout is segment
    assert spec.registry.get("isa/control_registers/DSS").bit_layout is segment
    assert spec.registry.get("isa/registers/formats/SEGMENT#M").name == "M"


def test_format_or_own_layout(tree: Tree) -> None:
    tree.write(
        "isa/registers/segment/ds/register.yaml",
        'name: DS\ndescription: test\nencoding: 0\nformat: isa/registers/formats/SEGMENT\nlayout: "____"\n',
    )
    with pytest.raises(LoadError, match="a format or its own layout, not both"):
        tree.load()


def test_format_is_as_wide_as_the_group(tree: Tree) -> None:
    tree.write(
        "isa/registers/state/flags/register.yaml",
        "name: FLAGS\ndescription: test\nformat: isa/registers/formats/SEGMENT\n",
    )
    with pytest.raises(LoadError, match="layout is 64 bits; isa/registers/STATE registers are 16"):
        tree.load()


def test_general_segment_registers_are_one_array(spec: Any) -> None:
    segment = spec.registry.get("isa/registers/SEGMENT")
    assert [(register.name, register.encoding) for register in segment.members] == [
        ("CS", None),
        ("DS", 0),
        ("SS", 1),
        ("XS", 2),
        ("GS0", 3),
        ("GS1", 4),
        ("GS2", 5),
        ("GS3", 6),
        ("GS4", 7),
    ]
    assert spec.registry.get("isa/registers/SEGMENT/GS4").description == "General segment register 4."


def test_link_state_follows_sections_3_8_and_3_9(spec: Any) -> None:
    link = spec.registry.get("isa/registers/LINK")
    assert [(r.name, r.encoding, r.reset.warm, r.reset.cold) for r in link.members] == [
        ("LPC", None, 0, 0),
        ("LPA", None, 0, 0),
    ]
    lpa = spec.registry.get("isa/registers/LINK/LPA")
    assert (lpa.layout.run("A").msb, lpa.layout.run("A").lsb) == (63, 63)
    assert (lpa.layout.run("P").msb, lpa.layout.run("P").lsb) == (62, 0)
    assert spec.registry.get("isa/registers/LINK/LPA#PA").name == "PA"
    key = spec.registry.get("isa/extensions/CFI/registers/LINK_KEY")
    assert [r.name for r in key.members] == ["LKL", "LKH"] and key.width == 64 and not key.encoded
