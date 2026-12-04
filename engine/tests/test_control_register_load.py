"""Loading control registers. Expected values come from manual section 3.10 and 14.11."""

from __future__ import annotations

import pytest
from conftest import MakeTree, Tree

from bedrock.control_register.kind import CONTROL_REGISTERS
from bedrock.errors import LoadError
from bedrock.isa import IsaSpec


def test_control_registers_load_with_manual_selectors(spec: IsaSpec) -> None:
    registers = spec.base.content(CONTROL_REGISTERS)
    assert len(registers) == 33
    selectors = {register.name: register.selector for register in registers}
    assert selectors["PTCR"] == 0x0000 and selectors["UINFO"] == 0x010F and selectors["PMC"] == 0x1100

    ptcr = spec.registry.get("isa/control_registers/PTCR")
    assert [
        (field.name, ptcr.layout.run(letter).msb, ptcr.layout.run(letter).lsb)
        for letter, field in ptcr.fields.labelled()
    ] == [
        ("ROOT_PAGE", 55, 14),
        ("TT", 3, 1),
        ("PE", 0, 0),
    ]
    tt = spec.registry.get("isa/control_registers/PTCR#TT").values.get()
    assert [(row.name, row.value) for row in tt.rows] == [("LA45", 0b010), ("LA56", 0b011)]

    isel = spec.registry.get("isa/control_registers/ISEL")
    assert isel.layout.run("B").msb == 19 and isel.layout.run("W").width == 18
    assert spec.registry.get("isa/control_registers/BOOTPC").reset.cold == "platform"
    icap = spec.registry.get("isa/control_registers/ICAP")
    assert (icap.reset.warm, icap.reset.cold) == ("implementation", "implementation")
    pc = spec.registry.get("isa/registers/SPECIAL/PC")
    assert pc.reset.warm.source.get() is spec.registry.get("isa/control_registers/BOOTPC")


@pytest.fixture
def tree(make_tree: MakeTree) -> Tree:
    return make_tree()


def test_selectors_are_unique(tree: Tree) -> None:
    tree.write("isa/control_registers/ascr/control_register.yaml", "name: ASCR\ndescription: test\nselector: 0x0000\n")
    with pytest.raises(LoadError, match="ControlSelector"):
        tree.load()


def test_a_reset_value_is_one_of_its_kinds(tree: Tree) -> None:
    tree.write(
        "isa/control_registers/icap/control_register.yaml",
        "name: ICAP\ndescription: test\nselector: 0x0300\nreset: {warm: unknown, cold: unknown}\n",
    )
    with pytest.raises(LoadError, match="isa/control_registers/icap"):
        tree.load()


def test_selector_fits_sixteen_bits(tree: Tree) -> None:
    tree.write("isa/control_registers/ascr/control_register.yaml", "name: ASCR\ndescription: test\nselector: 0x10000\n")
    with pytest.raises(LoadError, match="ASCR: 0x10000 is not a 16-bit number"):
        tree.load()


def test_layout_is_sixty_four_bits(tree: Tree) -> None:
    tree.write(
        "isa/control_registers/pmc/control_register.yaml",
        'name: PMC\ndescription: test\nselector: 0x1100\nlayout: "___E"\nfields:\n  E: {name: EN, description: e}\n',
    )
    with pytest.raises(LoadError, match="layout is 4 bits; control registers are 64"):
        tree.load()


def test_field_value_fits_the_field(tree: Tree) -> None:
    tree.replace(
        "isa/control_registers/ptcr/tt.yaml", "rows:\n", "rows:\n  - {value: 8, name: BIG, description: test}\n"
    )
    with pytest.raises(LoadError, match="value 8 does not fit isa/control_registers/PTCR#TT \\(3 bits\\)"):
        tree.load()


def test_field_values_do_not_repeat(tree: Tree) -> None:
    tree.replace(
        "isa/control_registers/ptcr/tt.yaml", "rows:\n", "rows:\n  - {value: 2, name: OTHER, description: b}\n"
    )
    with pytest.raises(LoadError, match="PTCR/TT numbers"):
        tree.load()


def test_control_register_names_are_registers_too(tree: Tree) -> None:
    tree.write("isa/registers/special/register.yaml", "- sp\n- pc\n- ptcr\n")
    tree.write("isa/registers/special/ptcr/register.yaml", "name: PTCR\ndescription: test\n")
    with pytest.raises(LoadError, match="key PTCR in RegisterName"):
        tree.load()


PTCR = "isa/control_registers/ptcr/control_register.yaml"


def test_listed_value_table_needs_its_file(tree: Tree) -> None:
    (tree.root / "isa/control_registers/ptcr/tt.yaml").unlink()
    with pytest.raises(LoadError, match="isa/control_registers/PTCR names tt, which does not exist"):
        tree.load()


def test_unlisted_file_is_not_a_value_table(tree: Tree) -> None:
    tree.replace(PTCR, "value_tables: [tt]\n", "")
    with pytest.raises(LoadError, match="isa/control_registers/PTCR/TT: no declaration at this path"):
        tree.load()


def test_field_values_is_a_table_of_its_declaration(tree: Tree) -> None:
    tree.replace(
        "isa/control_registers/ascr/control_register.yaml",
        "{name: AE, ",
        "{name: AE, values: isa/control_registers/PTCR/TT, ",
    )
    with pytest.raises(LoadError, match="ASCR#AE: isa/control_registers/PTCR/TT is not a value table its declaration"):
        tree.load()
