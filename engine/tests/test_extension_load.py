"""Loading extensions: their sizes and instructions. Expected values come from the FADD and VADD entries."""

from __future__ import annotations

import shutil
import textwrap
from pathlib import Path

import pytest

from bedrock.errors import LoadError
from bedrock.isa import load_isa

SPEC = Path(__file__).resolve().parents[2]


def test_extensions_load_with_their_sizes() -> None:
    spec = load_isa(SPEC)
    fp, vector = spec.extensions.label("FP"), spec.extensions.label("VECTOR")

    assert (fp.path, fp.name, vector.name) == ("isa/extensions/FP", "FP", "VECTOR")
    sizes = fp.content("size")
    assert [(size.name, size.bytes) for size in sizes.sizes] == [("H", 2), ("S", 4), ("D", 8)]
    hsd = sizes.sets.label("SIZE_HSD")
    assert [(code.name, code.value) for code in hsd.codes] == [("H", 1), ("S", 2), ("D", 3)]

    fadd = fp.content("instructions").label("FADD")
    assert fadd.path == "isa/extensions/FP/instructions/FADD"
    assert fadd.repeat.rep and fadd.repeat.repcc_observes is None
    form = fadd.forms[0]
    assert form.fields.label("z").table.get() is sizes.sets.label("SIZE_SD")

    vadd = vector.content("instructions").label("VADD")
    form = vadd.forms[0]
    assert form.encoding.width == 34
    assert [(run.letter, run.msb, run.lsb) for run in form.encoding.runs] == [
        ("x", 17, 15),
        ("p", 13, 10),
        ("v", 9, 5),
        ("w", 4, 0),
    ]
    assert form.fields.label("x").table.get().path == "isa/size#SIZE_BWLQ"


class Tree:
    """A base with the real size table, registers and control registers, and the given extensions."""

    def __init__(self, root: Path) -> None:
        self.root = root
        (root / "isa").mkdir()
        (root / "isa/base.yaml").write_text("name: BASE\ndescription: test\n")
        shutil.copy(SPEC / "isa/size.yaml", root / "isa/size.yaml")
        shutil.copytree(SPEC / "isa/registers", root / "isa/registers")
        shutil.copytree(SPEC / "isa/control_registers", root / "isa/control_registers")
        self.extensions: list[str] = []

    def extension(self, name: str, unit: str = "", size: str = "", instruction: str = "") -> None:
        directory = self.root / "isa/extensions" / name
        directory.mkdir(parents=True)
        bit = "" if "cpuid:" in unit else f"cpuid: {{index: 1, bit: {len(self.extensions)}}}\n"
        (directory / "extension.yaml").write_text(
            f"name: {name.upper()}\ndescription: test\n" + bit + textwrap.dedent(unit)
        )
        for part in ("engine", "registers"):
            source = SPEC / "isa/extensions" / name / part
            if source.is_dir():
                shutil.copytree(source, directory / part)
        if size:
            (directory / "size.yaml").write_text(textwrap.dedent(size))
        if instruction:
            (directory / "instructions/only").mkdir(parents=True)
            (directory / "instructions/instruction.yaml").write_text("- only\n")
            (directory / "instructions/only/instruction.yaml").write_text("name: ONLY\n" + textwrap.dedent(instruction))
        self.extensions.append(name)
        listing = "".join(f"- {item}\n" for item in self.extensions)
        (self.root / "isa/extensions/extension.yaml").write_text(listing)

    def load(self) -> object:
        return load_isa(self.root)


FP_SIZES = """\
sizes:
  S: {bytes: 4}
  D: {bytes: 8}
sets:
  SIZE_SD:
    - {size: S, value: 0}
    - {size: D, value: 1}
"""


def instruction(table: str, encoding: str = "101000z010ssssdddd") -> str:
    return f"""\
description: test
privilege: unprivileged
flags: {{Z: unchanged, N: unchanged, C: unchanged, V: unchanged}}
forms:
  - opcode_space: medium
    encoding: "{encoding}"
    fields:
      z: {{name: size, kind: size, table: {table}}}
      s: {{name: src, kind: register, group: isa/extensions/FP/registers/FLOAT, access: read, width: size}}
      d: {{name: dst, kind: register, group: isa/extensions/FP/registers/FLOAT, access: read_write, width: size}}
    syntax_order: [src, dst]
"""


@pytest.fixture
def tree(tmp_path: Path) -> Tree:
    return Tree(tmp_path)


def test_extension_uses_its_own_size_set(tree: Tree) -> None:
    tree.extension("fp", size=FP_SIZES, instruction=instruction("isa/extensions/FP/size#SIZE_SD"))
    tree.load()


def test_dependent_extension_uses_the_size_set_it_depends_on(tree: Tree) -> None:
    tree.extension("fp", size=FP_SIZES)
    tree.extension(
        "vectorfp",
        unit="depends: [isa/extensions/FP]\n",
        instruction=instruction("isa/extensions/FP/size#SIZE_SD"),
    )
    tree.load()


def test_extension_cannot_use_a_unit_it_does_not_depend_on(tree: Tree) -> None:
    sizes = """\
    sets:
      SIZE_S:
        - {size: isa/extensions/FP/size#S, value: 0}
    """
    tree.extension("fp", size=FP_SIZES)
    tree.extension("vector", size=sizes)
    with pytest.raises(LoadError, match="belongs to FP, which VECTOR does not depend on"):
        tree.load()


def test_extension_cannot_use_a_register_group_of_a_unit_it_does_not_depend_on(tree: Tree) -> None:
    tree.extension("fp", size=FP_SIZES)
    tree.extension("vector", instruction=instruction("isa/size#SIZE_LQ"))
    with pytest.raises(LoadError, match="belongs to FP, which VECTOR does not depend on"):
        tree.load()


def test_size_names_are_unique_across_units(tree: Tree) -> None:
    tree.extension("fp", size=FP_SIZES.replace("D: {bytes: 8}", "Q: {bytes: 8}").replace("size: D", "size: Q"))
    with pytest.raises(LoadError, match="key Q in Size"):
        tree.load()


def test_size_set_row_can_point_at_a_size_of_another_unit(tree: Tree) -> None:
    sizes = """\
    sets:
      SIZE_SQ:
        - {size: isa/extensions/FP/size#S, value: 0}
        - {size: isa/size#Q, value: 1}
    """
    tree.extension("fp", size=FP_SIZES)
    tree.extension("other", unit="depends: [isa/extensions/FP]\n", size=sizes)
    spec = tree.load()
    codes = spec.extensions[1].content("size").sets.label("SIZE_SQ").codes
    assert [(code.name, code.target.bytes) for code in codes] == [("S", 4), ("Q", 8)]


def test_extension_directory_follows_figure_16_4() -> None:
    spec = load_isa(SPEC)
    bits = {unit.name: (unit.cpuid.index, unit.cpuid.bit, unit.cpuid.leaf) for unit in spec.extensions}
    assert bits == {
        "FP": (1, 0, 1),
        "FPTRANSA": (1, 1, 2),
        "VECTOR": (1, 2, 3),
        "VECTORFP": (1, 3, 4),
        "WAIT": (1, 4, 5),
        "CFI": (1, 5, 6),
    }
    vectorfp = spec.extensions.label("VECTORFP")
    assert [dependency.get().name for dependency in vectorfp.depends] == ["VECTOR", "FP"]


def test_extensions_do_not_share_a_cpuid_bit(tree: Tree) -> None:
    tree.extension("fp")
    tree.extension("other", unit="cpuid: {index: 1, bit: 0}\n")
    with pytest.raises(LoadError, match="ExtensionLeaf"):
        tree.load()


def test_extension_needs_a_cpuid_bit(tmp_path: Path) -> None:
    tree = Tree(tmp_path)
    tree.extension("fp")
    (tmp_path / "isa/extensions/fp/extension.yaml").write_text("name: FP\ndescription: test\n")
    with pytest.raises(LoadError, match="needs its cpuid bit"):
        tree.load()


def test_base_has_no_cpuid(tmp_path: Path) -> None:
    tree = Tree(tmp_path)
    (tmp_path / "isa/base.yaml").write_text("name: BASE\ndescription: test\ncpuid: {index: 1, bit: 9}\n")
    with pytest.raises(LoadError, match="the base has no depends and no cpuid"):
        tree.load()
