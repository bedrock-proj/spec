"""Loading registers. Expected values come from manual sections 3.1 through 3.5 and 14.11."""

from __future__ import annotations

import shutil
import textwrap
from pathlib import Path

import pytest

from bedrock.errors import LoadError
from bedrock.isa import load_isa

SPEC = Path(__file__).resolve().parents[2]


def test_registers_load_with_manual_layouts() -> None:
    spec = load_isa(SPEC)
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
    assert [r.name for r in state.members] == ["FLAGS", "STATUS", "FFLAGS", "FSTATUS"]
    assert spec.registry.get("isa/extensions/FP/registers/STATE/FSTATUS").layout.run("R").width == 2
    assert len(spec.registry.get("isa/extensions/VECTOR/registers/VECTOR").members) == 32


class Tree:
    """A copy of the real spec whose register files a test may change."""

    def __init__(self, root: Path) -> None:
        self.root = root
        shutil.copytree(SPEC / "isa", root / "isa", ignore=shutil.ignore_patterns("engine", "__pycache__"))
        for engine in (SPEC / "isa/extensions").glob("*/engine"):
            shutil.copytree(engine, root / engine.relative_to(SPEC), ignore=shutil.ignore_patterns("__pycache__"))

    def write(self, relative: str, body: str) -> None:
        path = self.root / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(textwrap.dedent(body))

    def load(self) -> object:
        return load_isa(self.root)


@pytest.fixture
def tree(tmp_path: Path) -> Tree:
    return Tree(tmp_path)


def test_real_copy_loads(tree: Tree) -> None:
    tree.load()


def test_encoding_repeats_in_a_group(tree: Tree) -> None:
    tree.write("isa/registers/general/register.yaml", "- rn\n- extra\n")
    tree.write("isa/registers/general/extra/register.yaml", "name: EXTRA\ndescription: test\nencoding: 0\n")
    with pytest.raises(LoadError, match="Encoding\\[isa/registers/GENERAL\\]"):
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


def test_width_rule_comes_from_a_unit_it_depends_on(tree: Tree) -> None:
    tree.write("isa/registers/special/group.yaml", "name: SPECIAL\ndescription: test\nwidth: VLEN\nencoded: false\n")
    with pytest.raises(LoadError, match="no width rule VLEN for BASE"):
        tree.load()


def test_register_names_are_unique_across_units(tree: Tree) -> None:
    tree.write("isa/extensions/fp/registers/float/register.yaml", "- fn\n- r0\n")
    tree.write("isa/extensions/fp/registers/float/r0/register.yaml", "name: R0\ndescription: test\nencoding: 0\n")
    with pytest.raises(LoadError, match="key R0 in Register"):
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


def test_added_registers_follow_the_target_group(tree: Tree) -> None:
    tree.write("isa/extensions/fp/registers/state/group.yaml", "name: STATE\naugments: isa/registers/SPECIAL\n")
    tree.write("isa/extensions/fp/registers/state/register.yaml", "- extra\n")
    tree.write("isa/extensions/fp/registers/state/extra/register.yaml", "name: EXTRA\ndescription: test\nencoding: 1\n")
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


def test_fixed_register_operand_points_at_a_register(tree: Tree) -> None:
    path = "isa/instructions/add/instruction.yaml"
    body = (SPEC / path).read_text().replace("register: isa/registers/SPECIAL/SP", "register: isa/registers/SPECIAL", 1)
    tree.write(path, body)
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


def test_register_operands_point_at_their_group() -> None:
    spec = load_isa(SPEC)
    fadd = spec.registry.get("isa/extensions/FP/instructions/FADD").forms[0]
    assert fadd.fields.label("s").group.get() is spec.registry.get("isa/extensions/FP/registers/FLOAT")
    add = spec.registry.get("isa/instructions/ADD").forms
    assert add[1].fields.label("s").group.get().path == "isa/registers/GENERAL"
    assert add[0].implicit.label("dst").target.get().name == "SP"
    vector = spec.registry.get("isa/extensions/VECTOR/registers/VECTOR")
    assert vector.width == "VLEN" and spec.extensions.label("VECTOR").width_rules["VLEN"].bits(256) == 256


def test_array_name_needs_the_index(tree: Tree) -> None:
    tree.write("isa/registers/general/rn/register.yaml", "name: R\narray: {n: {start: 0, end: 1}}\ndescription: test\n")
    with pytest.raises(LoadError, match="needs \\{n\\}"):
        tree.load()


def test_array_member_cannot_take_the_path_of_another_member(tree: Tree) -> None:
    tree.write("isa/registers/general/register.yaml", "- rn\n- r3\n")
    tree.write("isa/registers/general/r3/register.yaml", "name: R3\ndescription: test\nencoding: 3\n")
    with pytest.raises(LoadError, match="isa/registers/GENERAL/R3: a declaration with this path already exists"):
        tree.load()


def test_segment_group_has_an_unselectable_cs() -> None:
    segment = load_isa(SPEC).registry.get("isa/registers/SEGMENT")
    assert [(r.name, r.encoding) for r in segment.members][:4] == [("CS", None), ("DS", 0), ("SS", 1), ("GS0", 2)]


def test_segment_registers_share_the_segment_format() -> None:
    spec = load_isa(SPEC)
    segment = spec.registry.get("isa/registers/formats/SEGMENT")
    assert [
        (field.name, segment.layout.run(letter).msb, segment.layout.run(letter).lsb)
        for letter, field in segment.fields.labelled()
    ] == [
        ("BASE_PAGE", 63, 12),
        ("E", 11, 7),
        ("M", 6, 1),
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


def test_general_segment_registers_are_one_array() -> None:
    spec = load_isa(SPEC)
    segment = spec.registry.get("isa/registers/SEGMENT")
    assert [(register.name, register.encoding) for register in segment.members] == [
        ("CS", None),
        ("DS", 0),
        ("SS", 1),
        ("GS0", 2),
        ("GS1", 3),
        ("GS2", 4),
        ("GS3", 5),
        ("GS4", 6),
        ("GS5", 7),
    ]
    assert spec.registry.get("isa/registers/SEGMENT/GS5").description == "General segment register 5."
