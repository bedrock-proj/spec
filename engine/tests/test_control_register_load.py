"""Loading control registers. Expected values come from manual section 3.10 and 14.11."""

from __future__ import annotations

import shutil
import textwrap
from pathlib import Path

import pytest

from bedrock.errors import LoadError
from bedrock.isa import load_isa

SPEC = Path(__file__).resolve().parents[2]


def test_control_registers_load_with_manual_selectors() -> None:
    spec = load_isa(SPEC)
    registers = spec.base.content("control_registers")
    assert len(registers) == 31
    selectors = {register.name: register.selector for register in registers}
    assert selectors["PTCR"] == 0x0000 and selectors["UINFO"] == 0x010E and selectors["PMC"] == 0x1100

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
    pc = spec.registry.get("isa/registers/SPECIAL/PC")
    assert pc.reset.warm.source.get() is spec.registry.get("isa/control_registers/BOOTPC")


class Tree:
    def __init__(self, root: Path) -> None:
        self.root = root
        shutil.copytree(SPEC / "isa", root / "isa", ignore=shutil.ignore_patterns("__pycache__"))

    def write(self, relative: str, body: str) -> None:
        path = self.root / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(textwrap.dedent(body))

    def load(self) -> object:
        return load_isa(self.root)


@pytest.fixture
def tree(tmp_path: Path) -> Tree:
    return Tree(tmp_path)


def test_selectors_are_unique(tree: Tree) -> None:
    tree.write("isa/control_registers/ascr/control_register.yaml", "name: ASCR\ndescription: test\nselector: 0x0000\n")
    with pytest.raises(LoadError, match="ControlSelector"):
        tree.load()


def test_selector_fits_sixteen_bits(tree: Tree) -> None:
    tree.write("isa/control_registers/ascr/control_register.yaml", "name: ASCR\ndescription: test\nselector: 0x10000\n")
    with pytest.raises(LoadError, match="selector"):
        tree.load()


def test_layout_is_sixty_four_bits(tree: Tree) -> None:
    tree.write(
        "isa/control_registers/pmc/control_register.yaml",
        'name: PMC\ndescription: test\nselector: 0x1100\nlayout: "___E"\nfields:\n  E: {name: EN, description: e}\n',
    )
    with pytest.raises(LoadError, match="layout is 4 bits; control registers are 64"):
        tree.load()


def test_field_value_fits_the_field(tree: Tree) -> None:
    tree.write("isa/control_registers/ptcr/tt.yaml", "name: TT\nrows:\n  - {value: 8, name: BIG, description: test}\n")
    with pytest.raises(LoadError, match="value 8 does not fit isa/control_registers/PTCR#TT \\(3 bits\\)"):
        tree.load()


def test_field_values_do_not_repeat(tree: Tree) -> None:
    tree.write(
        "isa/control_registers/ptcr/tt.yaml",
        "name: TT\nrows:\n  - {value: 2, name: LA45, description: a}\n  - {value: 2, name: OTHER, description: b}\n",
    )
    with pytest.raises(LoadError, match="PTCR/TT values"):
        tree.load()


def test_control_register_names_are_registers_too(tree: Tree) -> None:
    tree.write("isa/registers/special/register.yaml", "- sp\n- pc\n- ptcr\n")
    tree.write("isa/registers/special/ptcr/register.yaml", "name: PTCR\ndescription: test\n")
    with pytest.raises(LoadError, match="key PTCR in Register"):
        tree.load()
