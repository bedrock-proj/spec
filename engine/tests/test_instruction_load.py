"""Loading instructions into memory. Expected values come from the ADD entry of the reference manual."""

from __future__ import annotations

import shutil
import textwrap
from pathlib import Path

import pytest

from bedrock.errors import LoadError
from bedrock.isa import load_isa

SPEC = Path(__file__).resolve().parents[2]


def test_add_loads_with_manual_encodings() -> None:
    spec = load_isa(SPEC)
    add = spec.base.content("instructions").label("ADD")

    assert add.path == "isa/instructions/ADD"
    assert add.name == "ADD"
    assert [form.opcode_space.value for form in add.forms] == ["extrashort", "short", "short"] + ["medium"] * 8

    short = add.forms[1]
    assert short.encoding.width == 14
    assert [(run.letter, run.msb, run.lsb) for run in short.encoding.runs] == [("z", 8, 8), ("s", 7, 4), ("d", 3, 0)]
    size = short.fields.label("z")
    assert size.table.get().path == "isa/size#SIZE_LQ"
    assert [(code.name, code.value) for code in size.table.get().codes] == [("L", 0), ("Q", 1)]
    assert short.fields.label("s").width.get() is size

    extrashort = add.forms[0]
    fixed_size = extrashort.implicit.label("size")
    assert fixed_size.size.get().bytes == 8
    assert extrashort.implicit.label("dst").width.get() is fixed_size
    assert extrashort.implicit.label("src").value == 8


class Tree:
    """A minimal spec tree that reuses the real size table, registers and control registers."""

    def __init__(self, root: Path) -> None:
        self.root = root
        (root / "isa/instructions").mkdir(parents=True)
        (root / "isa/base.yaml").write_text("name: BASE\ndescription: test\n")
        shutil.copy(SPEC / "isa/size.yaml", root / "isa/size.yaml")
        shutil.copytree(SPEC / "isa/registers", root / "isa/registers")
        shutil.copytree(SPEC / "isa/control_registers", root / "isa/control_registers")
        self.names: list[str] = []

    def instruction(self, name: str, body: str) -> None:
        directory = self.root / "isa/instructions" / name
        directory.mkdir()
        (directory / "instruction.yaml").write_text(f"name: {name.upper()}\n" + textwrap.dedent(body))
        self.names.append(name)
        listing = "".join(f"- {item}\n" for item in self.names)
        (self.root / "isa/instructions/instruction.yaml").write_text(listing)

    def load(self) -> object:
        return load_isa(self.root)


HEADER = """\
description: test
privilege: unprivileged
flags: {Z: unchanged, N: unchanged, C: unchanged, V: unchanged}
forms:
"""

REGISTER_FORM = """\
  - opcode_space: short
    encoding: "{encoding}"
    fields:
      z: {{name: size, kind: size, table: isa/size#SIZE_LQ{allowed}}}
      s: {{name: src, kind: register, group: isa/registers/GENERAL, access: read, width: size}}
      d: {{name: dst, kind: register, group: isa/registers/GENERAL, access: read_write, width: size}}
    syntax_order: [src, dst]
"""


def register_form(encoding: str = "00001zssssdddd", allowed: str = "") -> str:
    return REGISTER_FORM.format(encoding=encoding, allowed=allowed)


@pytest.fixture
def tree(tmp_path: Path) -> Tree:
    return Tree(tmp_path)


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


def test_opcode_space_length(tree: Tree) -> None:
    tree.instruction("add", HEADER + register_form(encoding="0001zssssdddd"))
    with pytest.raises(LoadError, match="14 bits after the framing"):
        tree.load()


def test_medium_selector_range(tree: Tree) -> None:
    body = HEADER + textwrap.indent(
        textwrap.dedent(
            """\
            - opcode_space: medium
              encoding: "111100000000000000"
              implicit:
                size: {size: isa/size#Q}
              syntax_order: []
            """
        ),
        "  ",
    )
    tree.instruction("nop", body)
    with pytest.raises(LoadError, match="outside medium: \\[60"):
        tree.load()


def test_overlapping_forms_in_one_opcode_space(tree: Tree) -> None:
    tree.instruction("add", HEADER + register_form())
    tree.instruction("sub", HEADER + register_form())
    with pytest.raises(LoadError, match="Opcode\\[short\\]"):
        tree.load()


def test_disjoint_allowed_values_do_not_overlap(tree: Tree) -> None:
    tree.instruction("add", HEADER + register_form(allowed=", allowed: [L]"))
    tree.instruction("sub", HEADER + register_form(allowed=", allowed: [Q]"))
    tree.load()


def test_listing_names_a_member_once(tree: Tree) -> None:
    tree.instruction("add", HEADER + register_form())
    (tree.root / "isa/instructions/instruction.yaml").write_text("- add\n- add\n")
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
    tree.instruction("add", HEADER + register_form().replace("isa/size#SIZE_LQ", "isa/size#Q"))
    with pytest.raises(LoadError, match="expected SizeSet, found Size"):
        tree.load()


def test_width_must_name_a_size_operand(tree: Tree) -> None:
    tree.instruction(
        "add", HEADER + register_form().replace("access: read_write, width: size", "access: read_write, width: src")
    )
    with pytest.raises(LoadError, match="not a size operand"):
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
    (tree.root / "isa/instructions/instruction.yaml").write_text("- add\n")
    with pytest.raises(LoadError, match="does not exist"):
        tree.load()


IMMEDIATE_FORM = """\
  - opcode_space: short
    encoding: "100011iiiiiiii"
    fields:
      i: {{name: src, kind: immediate, signed: false{bits}, access: read}}
    syntax_order: [src]
"""

PAYLOAD_FORM = """\
  - opcode_space: medium
    encoding: "111011110000000000"
    payload:
      src: {{kind: immediate, signed: true{bits}, access: read}}
    syntax_order: [src]
"""


def test_encoded_immediate_takes_its_width_from_the_field(tree: Tree) -> None:
    tree.instruction("add", HEADER + IMMEDIATE_FORM.format(bits=", bits: 8"))
    with pytest.raises(LoadError, match="takes its width from the field"):
        tree.load()


def test_payload_immediate_needs_bits(tree: Tree) -> None:
    tree.instruction("add", HEADER + PAYLOAD_FORM.format(bits=""))
    with pytest.raises(LoadError, match="needs bits"):
        tree.load()


def test_immediates_load_with_their_widths(tree: Tree) -> None:
    tree.instruction("add", HEADER + IMMEDIATE_FORM.format(bits="") + PAYLOAD_FORM.format(bits=", bits: 16"))
    forms = tree.load().base.content("instructions")[0].forms
    assert forms[0].encoding.run("i").width == 8 and not forms[0].fields.label("i").signed
    assert forms[1].payload.label("src").bits == 16 and forms[1].payload.label("src").signed
