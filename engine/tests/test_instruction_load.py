"""Loading instructions into memory. Expected values come from the ADD entry of the reference manual."""

from __future__ import annotations

import textwrap

import pytest
from conftest import MakeTree, Tree

from bedrock.errors import LoadError
from bedrock.instruction.kind import INSTRUCTIONS
from bedrock.isa import IsaSpec, read_isa


def test_add_loads_with_manual_encodings(spec: IsaSpec) -> None:
    add = spec.base.content(INSTRUCTIONS).label("ADD")

    assert add.path == "isa/instructions/ADD"
    assert add.name == "ADD"
    spaces = [form.opcode_space.get().name for form in add.forms]
    assert spaces == ["EXTRASHORT", "SHORT", "SHORT"] + ["MEDIUM"] * 7

    short = add.forms[1]
    encoding = short.variants[0].encoding
    assert encoding.width == 14
    assert [(run.letter, run.msb, run.lsb) for run in encoding.runs] == [("z", 8, 8), ("s", 7, 4), ("d", 3, 0)]
    size = short.fields.label("z")
    assert size.table.get().path == "isa/SIZE#SIZE_LQ"
    assert [(row.names(), row.value) for row in size.table.get().rows] == [(("L",), 0), (("Q",), 1)]
    assert short.fields.label("s").width.get() is size

    extrashort = add.forms[0]
    fixed_size = extrashort.fixed.label("size")
    assert fixed_size.size.get().bytes == 8
    assert extrashort.fixed.label("dst").width.get() is fixed_size
    assert extrashort.fixed.label("src").value == 8

    sp_immediate = add.forms[3]
    assert [(v.encoding.text, v.bits) for v in sp_immediate.variants] == [
        ("111011110000000000", {"src": 16}),
        ("111011110000000001", {"src": 32}),
    ]


HEADER = """\
description: test
privilege: unprivileged
flags: {write: {Z: unchanged, N: unchanged, C: unchanged, V: unchanged}}
forms:
"""

REGISTER_FORM = """\
  - opcode_space: isa/OPCODE_SPACE#SHORT
    variants:
      - {{encoding: "{encoding}"}}
    fields:
      z: {{name: size, kind: size, table: isa/SIZE#SIZE_LQ{allowed}}}
      s: {{name: src, kind: register, group: isa/registers/GENERAL, width: size}}
      d: {{name: dst, kind: register, group: isa/registers/GENERAL, width: size}}
    syntax_order: [src, dst]
"""


def register_form(encoding: str = "00001zssssdddd", allowed: str = "") -> str:
    return REGISTER_FORM.format(encoding=encoding, allowed=allowed)


@pytest.fixture
def tree(make_tree: MakeTree) -> Tree:
    return make_tree()


def test_minimal_tree_loads(tree: Tree) -> None:
    tree.instruction("add", HEADER + register_form())
    tree.load()


def test_letters_must_match_fields(tree: Tree) -> None:
    tree.instruction("add", HEADER + register_form(encoding="00001zsssseeee"))
    with pytest.raises(LoadError, match="do not match field letters"):
        tree.load()


def test_register_field_holds_every_encoding_of_its_group(tree: Tree) -> None:
    tree.instruction("add", HEADER + register_form(encoding="000010zsssdddd"))
    with pytest.raises(LoadError, match="field s \\(src\\) is 3 bits; R8 encodes as 8"):
        tree.load()


def test_reading_resolves_a_form_that_only_the_checks_reject(tree: Tree) -> None:
    tree.instruction("add", HEADER + register_form(encoding="000010zsssdddd"))
    add = read_isa(tree.root).base.content(INSTRUCTIONS).label("ADD")
    assert add.forms[0].fields.label("s").group.get().path == "isa/registers/GENERAL"


def test_opcode_space_length(tree: Tree) -> None:
    tree.instruction("add", HEADER + register_form(encoding="0001zssssdddd"))
    with pytest.raises(LoadError, match="14 bits after the framing"):
        tree.load()


def test_medium_class_values(tree: Tree) -> None:
    body = HEADER + textwrap.indent(
        textwrap.dedent(
            """\
            - opcode_space: isa/OPCODE_SPACE#MEDIUM
              variants: [{encoding: "111100000000000000"}]
              fixed:
                size: {kind: size, size: isa/SIZE#Q}
              syntax_order: []
            """
        ),
        "  ",
    )
    tree.instruction("nop", body)
    with pytest.raises(LoadError, match="outside MEDIUM: \\[240\\]"):
        tree.load()


def test_no_standard_form_in_the_custom_space(tree: Tree) -> None:
    body = HEADER + textwrap.indent(
        textwrap.dedent(
            """\
            - opcode_space: isa/OPCODE_SPACE#CUSTOM
              variants: [{encoding: "1111111100000000000000000000000000"}]
              fixed:
                size: {kind: size, size: isa/SIZE#Q}
              syntax_order: []
            """
        ),
        "  ",
    )
    tree.instruction("nop", body)
    with pytest.raises(LoadError, match="CUSTOM is reserved for custom extensions"):
        tree.load()


def test_overlapping_forms_in_one_opcode_space(tree: Tree) -> None:
    tree.instruction("add", HEADER + register_form())
    tree.instruction("sub", HEADER + register_form())
    with pytest.raises(LoadError, match="OpcodePattern\\[isa/OPCODE_SPACE#SHORT\\]"):
        tree.load()


def test_disjoint_allowed_values_do_not_overlap(tree: Tree) -> None:
    tree.instruction("add", HEADER + register_form(allowed=", allowed: [L]"))
    tree.instruction("sub", HEADER + register_form(allowed=", allowed: [Q]"))
    tree.load()


def test_listing_names_a_member_once(tree: Tree) -> None:
    tree.instruction("add", HEADER + register_form())
    tree.write("isa/instructions/instruction.yaml", "- add\n- add\n")
    with pytest.raises(LoadError, match="listed twice"):
        tree.load()


def test_unknown_key_is_rejected(tree: Tree) -> None:
    tree.instruction("add", HEADER.replace("privilege", "privlege") + register_form())
    with pytest.raises(LoadError, match="privlege"):
        tree.load()


def test_syntax_order_lists_every_list_operand(tree: Tree) -> None:
    tree.instruction("add", HEADER + register_form().replace("[src, dst]", "[src]"))
    with pytest.raises(LoadError, match="syntax_order"):
        tree.load()


def test_unresolved_reference(tree: Tree) -> None:
    tree.instruction("add", HEADER + register_form().replace("SIZE_LQ", "SIZE_XY"))
    with pytest.raises(LoadError, match="no declaration at this path"):
        tree.load()


def test_reference_to_wrong_kind(tree: Tree) -> None:
    tree.instruction("add", HEADER + register_form().replace("isa/SIZE#SIZE_LQ", "isa/SIZE#Q"))
    with pytest.raises(LoadError, match="expected SizeSet, found Size"):
        tree.load()


def test_width_must_name_a_size_operand(tree: Tree) -> None:
    dst = "name: dst, kind: register, group: isa/registers/GENERAL, width: size"
    tree.instruction("add", HEADER + register_form().replace(dst, dst.replace("width: size", "width: src")))
    with pytest.raises(LoadError, match="not a size operand"):
        tree.load()


def test_operands_other_than_stack_and_memory_state_no_access(tree: Tree) -> None:
    tree.instruction("add", HEADER + register_form().replace("width: size}", "width: size, access: read}", 1))
    with pytest.raises(LoadError, match="access\n  Extra inputs are not permitted"):
        tree.load()


def test_size_field_must_hold_the_table(tree: Tree) -> None:
    tree.instruction("add", HEADER + register_form().replace("SIZE_LQ", "SIZE_BWLQ"))
    with pytest.raises(LoadError, match="needs 2"):
        tree.load()


def test_repcc_operand_exists_in_every_form(tree: Tree) -> None:
    body = HEADER.replace("flags:", "repeat: {rep: true, repcc_observes: out}\nflags:") + register_form()
    tree.instruction("add", body)
    with pytest.raises(LoadError, match="no operand out"):
        tree.load()


def test_listed_member_needs_its_file(tree: Tree) -> None:
    tree.write("isa/instructions/instruction.yaml", "- add\n")
    with pytest.raises(LoadError, match="does not exist"):
        tree.load()


IMMEDIATE_FORM = """\
  - opcode_space: isa/OPCODE_SPACE#SHORT
    variants:
      - {encoding: "100011iiiiiiii"}
    fields:
      i: {name: src, kind: immediate, signed: false}
    syntax_order: [src]
"""

PAYLOAD_FORM = """\
  - opcode_space: isa/OPCODE_SPACE#MEDIUM
    variants:
      - {{encoding: "111011110000000000"{bits}}}
      - {{encoding: "111011110000000001", bits: {{src: 32}}}}
    payload:
      src: {{kind: immediate, signed: true}}
    syntax_order: [src]
"""


def test_payload_operand_takes_its_bits_from_every_variant(tree: Tree) -> None:
    tree.instruction("add", HEADER + PAYLOAD_FORM.format(bits=""))
    with pytest.raises(LoadError, match="gives bits for \\[\\], not \\['src'\\]"):
        tree.load()


def test_variant_bits_name_payload_operands(tree: Tree) -> None:
    tree.instruction("add", HEADER + PAYLOAD_FORM.format(bits=", bits: {src: 16, other: 8}"))
    with pytest.raises(LoadError, match="gives bits for \\['other', 'src'\\]"):
        tree.load()


def test_immediates_load_with_their_widths(tree: Tree) -> None:
    tree.instruction("add", HEADER + IMMEDIATE_FORM + PAYLOAD_FORM.format(bits=", bits: {src: 16}"))
    forms = tree.load().registry.get("isa/instructions/ADD").forms
    assert forms[0].variants[0].encoding.run("i").width == 8 and not forms[0].fields.label("i").signed
    assert [variant.bits["src"] for variant in forms[1].variants] == [16, 32]
    assert forms[1].payload.label("src").signed


def test_each_variant_takes_its_own_opcode_key(tree: Tree) -> None:
    tree.instruction("add", HEADER + PAYLOAD_FORM.format(bits=", bits: {src: 16}"))
    other = PAYLOAD_FORM.format(bits=", bits: {src: 16}").replace('"111011110000000000"', '"111011110000000010"')
    tree.instruction("sub", HEADER + other)
    with pytest.raises(LoadError, match="key 111011110000000001 in OpcodePattern"):
        tree.load()


def test_flags_name_every_field_of_the_flags_register(tree: Tree) -> None:
    tree.instruction("add", HEADER.replace(", V: unchanged", "") + register_form())
    with pytest.raises(LoadError, match="flags write names \\['C', 'N', 'Z'\\], not FLAGS fields"):
        tree.load()


def test_flags_name_only_fields_of_the_flags_register(tree: Tree) -> None:
    tree.instruction("add", HEADER.replace("V: unchanged", "V: unchanged, X: zero") + register_form())
    with pytest.raises(LoadError, match="not FLAGS fields"):
        tree.load()


def test_an_instruction_writes_all_four_flags_or_none(tree: Tree) -> None:
    # Flags and Condition Codes chapter: an instruction writes all four flags or none of them.
    tree.instruction("add", HEADER.replace("V: unchanged", "V: zero") + register_form())
    with pytest.raises(LoadError, match="writes some flags and leaves"):
        tree.load()


COMPUTED_Z = "flags: {write: {Z: computed, N: zero, C: zero, V: zero}"


def test_each_computed_flag_has_one_rule(tree: Tree) -> None:
    tree.instruction(
        "add",
        HEADER.replace("flags: {write: {Z: unchanged, N: unchanged, C: unchanged, V: unchanged}", COMPUTED_Z)
        + register_form(),
    )
    with pytest.raises(LoadError, match="flags rules names \\[\\]; each computed flag \\['Z'\\]"):
        tree.load()


def test_only_a_computed_flag_has_a_rule(tree: Tree) -> None:
    flags = COMPUTED_Z + ", rules: {Z: zero result, N: never}"
    tree.instruction(
        "add",
        HEADER.replace("flags: {write: {Z: unchanged, N: unchanged, C: unchanged, V: unchanged}", flags)
        + register_form(),
    )
    with pytest.raises(LoadError, match="flags rules names \\['N', 'Z'\\]; each computed flag \\['Z'\\]"):
        tree.load()


def test_a_rule_for_each_computed_flag_loads(tree: Tree) -> None:
    flags = COMPUTED_Z + ", rules: {Z: 1 when the result is 0}"
    tree.instruction(
        "add",
        HEADER.replace("flags: {write: {Z: unchanged, N: unchanged, C: unchanged, V: unchanged}", flags)
        + register_form(),
    )
    add = tree.load().registry.get("isa/instructions/ADD")
    assert add.flags.rules == {"Z": "1 when the result is 0"}


@pytest.mark.parametrize(
    "flags",
    [
        "flags: {write: {Z: copied, N: copied, C: copied, V: copied}",  # copied flags without a source
        "flags: {write: {Z: zero, N: zero, C: zero, V: zero}, source: the record",  # a source without a copied flag
    ],
)
def test_flags_source_is_there_exactly_when_a_flag_is_copied(tree: Tree, flags: str) -> None:
    tree.instruction(
        "add",
        HEADER.replace("flags: {write: {Z: unchanged, N: unchanged, C: unchanged, V: unchanged}", flags)
        + register_form(),
    )
    with pytest.raises(LoadError, match="flags source is the value of the copied flags"):
        tree.load()


def test_flags_read_names_only_fields_of_the_flags_register(tree: Tree) -> None:
    tree.instruction("add", HEADER.replace("flags: {", "flags: {read: [C, X], ") + register_form())
    with pytest.raises(LoadError, match="flags read names \\['C', 'X'\\]"):
        tree.load()


def test_flags_read_through_a_condition_needs_the_operand_in_every_form(tree: Tree) -> None:
    tree.instruction("add", HEADER.replace("flags: {", "flags: {read: {condition: cc}, ") + register_form())
    with pytest.raises(LoadError, match="form 0: cc is no operand that selects a condition"):
        tree.load()


def test_flags_read_through_a_condition_needs_a_condition_operand(tree: Tree) -> None:
    # Flags and Condition Codes chapter: the bits a condition tests come from the condition code table.
    tree.instruction("add", HEADER.replace("flags: {", "flags: {read: {condition: src}, ") + register_form())
    with pytest.raises(LoadError, match="form 0: src is no operand that selects a condition"):
        tree.load()


def test_computed_is_not_an_operand_name(tree: Tree) -> None:
    tree.instruction(
        "add", HEADER + register_form().replace("name: src", "name: computed").replace("[src, dst]", "[computed, dst]")
    )
    with pytest.raises(LoadError, match="computed is not an operand name"):
        tree.load()


def test_repcc_may_observe_the_computed_result(tree: Tree) -> None:
    body = HEADER.replace("flags:", "repeat: {rep: true, repcc_observes: computed}\nflags:") + register_form()
    tree.instruction("add", body)
    repeat = tree.load().registry.get("isa/instructions/ADD").repeat
    assert type(repeat.repcc_observes).__name__ == "ComputedResult"


FP_FORM = """\
  - opcode_space: isa/OPCODE_SPACE#XXLONG
    variants:
      - {encoding: "1111111011111111111111111111111111ssssdddd"}
    fields:
      s: {name: src, kind: register, group: isa/extensions/FP/registers/FLOAT, width: size}
      d: {name: dst, kind: register, group: isa/registers/GENERAL, width: size}
    fixed:
      size: {kind: size, size: isa/extensions/FP/SIZE#D}
    syntax_order: [src, dst]
"""


def test_extension_adds_forms_to_a_base_instruction(make_tree: MakeTree) -> None:
    tree = make_tree(instructions=["add"])
    tree.write(
        "isa/extensions/fp/instructions/add/instruction.yaml",
        "name: ADD\naugments: isa/instructions/ADD\nforms:\n" + FP_FORM,
    )
    tree.append("isa/extensions/fp/instructions/instruction.yaml", "add")
    add = tree.load().registry.get("isa/instructions/ADD")
    assert len(add.forms) == 11 and add.forms[10].fields.label("s").group.get().identity == "FLOAT"


def test_the_keys_of_an_instruction_operand_table_are_checked(make_tree: MakeTree) -> None:
    tree = make_tree(instructions=["fmovcr"])
    tree.replace("isa/extensions/fp/instructions/fmovcr/constant.yaml", "{value: 0x01,", "{value: 0x00,")
    with pytest.raises(LoadError, match="key 0x0 in .*FMOVCR/CONSTANT numbers conflicts"):
        tree.load()


def test_added_forms_follow_the_adding_unit(make_tree: MakeTree) -> None:
    tree = make_tree(instructions=["add"])
    tree.write(
        "isa/extensions/vector/instructions/add/instruction.yaml",
        "name: ADD\naugments: isa/instructions/ADD\nforms:\n" + FP_FORM,
    )
    tree.append("isa/extensions/vector/instructions/instruction.yaml", "add")
    with pytest.raises(LoadError, match="belongs to FP, which VECTOR does not depend on"):
        tree.load()


def roles(entries: str) -> str:
    """HEADER with the operand roles entries (YAML flow map body) before forms."""
    return HEADER.replace("forms:\n", f"operands: {{{entries}}}\nforms:\n")


def test_roles_cover_every_operand_but_the_size(tree: Tree) -> None:
    tree.instruction("add", roles("src: The addend.") + register_form())
    with pytest.raises(LoadError, match="operands gives no role to dst"):
        tree.load()


def test_a_role_names_an_operand_of_a_form(tree: Tree) -> None:
    tree.instruction("add", roles("src: The addend., dst: The sum., carry: The carry.") + register_form())
    with pytest.raises(LoadError, match="operands gives a role to carry, which no form has"):
        tree.load()


def test_the_size_operand_takes_no_role(tree: Tree) -> None:
    tree.instruction("add", roles("src: The addend., dst: The sum., size: The size.") + register_form())
    with pytest.raises(LoadError, match="operands gives a role to size, which sets the size"):
        tree.load()


def test_every_instruction_gives_its_operands_roles(tree: Tree) -> None:
    tree.write("isa/instructions/add/instruction.yaml", "name: ADD\ntitle: test\n" + HEADER + register_form())
    tree.append("isa/instructions/instruction.yaml", "add")
    with pytest.raises(LoadError, match="operands gives no role to dst, src"):
        tree.load()


def test_repcc_eligible_needs_rep_eligible(make_tree: MakeTree) -> None:
    tree = make_tree(instructions=["mulhu"])
    tree.replace(
        "isa/instructions/mulhu/instruction.yaml",
        "{rep: true, repcc_observes: dst}",
        "{rep: false, repcc_observes: dst}",
    )
    with pytest.raises(LoadError, match="mulhu/instruction.yaml(.|\n)*REPcc eligible needs REP eligible"):
        tree.load()
