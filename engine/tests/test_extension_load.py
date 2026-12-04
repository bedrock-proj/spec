"""Loading extensions: their sizes and instructions. Expected values come from the FADD and VADD entries."""

from __future__ import annotations

import re
import shutil
import textwrap

import pytest
from conftest import SPEC, MakeTree, Tree, with_placeholder_roles

from bedrock.errors import LoadError
from bedrock.instruction.kind import INSTRUCTIONS
from bedrock.isa import IsaSpec
from bedrock.size.kind import SIZE


def test_each_unit_knows_its_own_file(spec: IsaSpec) -> None:
    fp = spec.extensions.label("FP")
    assert (spec.base.source_file, spec.base.root) == ("isa/base.yaml", "isa")
    assert (fp.source_file, fp.root) == ("isa/extensions/fp/extension.yaml", "isa/extensions/fp")


def test_extensions_load_with_their_sizes(spec: IsaSpec) -> None:
    fp, vector = spec.extensions.label("FP"), spec.extensions.label("VECTOR")

    assert (fp.path, fp.name, vector.name) == ("isa/extensions/FP", "FP", "VECTOR")
    sizes = fp.content(SIZE)
    assert sizes.path == "isa/extensions/FP/SIZE"
    assert [(size.name, size.bytes) for size in sizes.sizes] == [("H", 2), ("S", 4), ("D", 8)]
    hsd = sizes.sets.label("SIZE_HSD")
    assert [(row.names()[0], row.value) for row in hsd.rows] == [("H", 1), ("S", 2), ("D", 3)]

    fadd = fp.content(INSTRUCTIONS).label("FADD")
    assert fadd.path == "isa/extensions/FP/instructions/FADD"
    assert fadd.repeat.rep and fadd.repeat.repcc_observes is None
    form = fadd.forms[0]
    assert form.fields.label("z").table.get() is sizes.sets.label("SIZE_SD")

    vand = vector.content(INSTRUCTIONS).label("VAND")
    form = vand.forms[0]
    encoding = form.variants[0].encoding
    assert encoding.width == 34
    assert [(run.letter, run.msb, run.lsb) for run in encoding.runs] == [
        ("z", 16, 15),
        ("p", 13, 10),
        ("v", 9, 5),
        ("w", 4, 0),
    ]
    assert form.fields.label("z").table.get().path == "isa/SIZE#SIZE_BWLQ"


FEATURES = "isa/cpuid/classes/extension/leaves/directory/indices/features/index.yaml"
FEATURES_PATH = "isa/cpuid/classes/EXTENSION/EXTENSION_DIRECTORY/FEATURES"


def availability_bits(tree: Tree, names: list[str]) -> None:
    """The extension directory's FEATURES index with one availability bit per name, from bit 0."""
    letters = "ABCDEFGHIJKLMNOPQRSTUVWXYZ"[: len(names)]
    fields = "".join(
        f"  {letter}: {{name: {name}, kind: predicate, description: test}}\n"
        for letter, name in zip(letters, names, strict=True)
    )
    tree.write(
        FEATURES,
        f'name: FEATURES\nindex: 1\ndescription: test\nlayout: "{"_" * (64 - len(names))}{letters[::-1]}"\n'
        + (f"fields:\n{fields}" if names else ""),
    )


def extension(
    tree: Tree, name: str, unit: str = "", size: str = "", instruction: str = "", availability: str | None = None
) -> None:
    """Adds extension name, listed last: its declaration, its availability bit (a new FEATURES bit unless
    availability names another extension's), the real engine and registers, and the given files.
    """
    directory = f"isa/extensions/{name}"
    if availability is None:
        availability = name.upper()
        names = re.findall(r"name: (\w+), kind", (tree.root / FEATURES).read_text())
        availability_bits(tree, [*names, availability])
    tree.write(
        f"{directory}/extension.yaml",
        f"name: {name.upper()}\ndescription: test\navailability: {FEATURES_PATH}#{availability}\n"
        + textwrap.dedent(unit),
    )
    for part in ("engine", "registers"):
        source = SPEC / directory / part
        if source.is_dir():
            shutil.copytree(source, tree.root / directory / part, ignore=shutil.ignore_patterns("__pycache__"))
    if size:
        tree.write(f"{directory}/size.yaml", size)
    if instruction:
        tree.write(f"{directory}/instructions/instruction.yaml", "- only\n")
        tree.write(
            f"{directory}/instructions/only/instruction.yaml",
            "name: ONLY\ntitle: test\n" + with_placeholder_roles(textwrap.dedent(instruction)),
        )
    tree.append("isa/extensions/extension.yaml", name)


FP_SIZES = """\
name: SIZE
sizes:
  S: {title: Single, bytes: 4, format: binary32}
  D: {title: Double, bytes: 8, format: binary64}
sets:
  SIZE_SD:
    - {size: isa/extensions/FP/SIZE#S, value: 0}
    - {size: isa/extensions/FP/SIZE#D, value: 1}
"""


def instruction(table: str, encoding: str = "101000z010ssssdddd", fflags: bool = True) -> str:
    """An instruction of a unit; fflags is for a unit that depends on FP."""
    fflags_line = "fflags: {write: {NV: unchanged, DZ: unchanged, OF: unchanged, UF: unchanged, NX: unchanged}}\n"
    return f"""\
description: test
privilege: unprivileged
flags: {{write: {{Z: unchanged, N: unchanged, C: unchanged, V: unchanged}}}}
{fflags_line if fflags else ""}forms:
  - opcode_space: isa/OPCODE_SPACE#MEDIUM
    variants:
      - {{encoding: "{encoding}"}}
    fields:
      z: {{name: size, kind: size, table: {table}}}
      s: {{name: src, kind: register, group: isa/extensions/FP/registers/FLOAT, width: size}}
      d: {{name: dst, kind: register, group: isa/extensions/FP/registers/FLOAT, width: size}}
    syntax_order: [src, dst]
"""


@pytest.fixture
def tree(make_tree: MakeTree) -> Tree:
    made: Tree = make_tree(extensions=())
    availability_bits(made, [])
    return made


def test_extension_uses_its_own_size_set(tree: Tree) -> None:
    extension(tree, "fp", size=FP_SIZES, instruction=instruction("isa/extensions/FP/SIZE#SIZE_SD"))
    tree.load()


def test_dependent_extension_uses_the_size_set_it_depends_on(tree: Tree) -> None:
    extension(tree, "fp", size=FP_SIZES)
    extension(
        tree,
        "vectorfp",
        unit="depends: [isa/extensions/FP]\n",
        instruction=instruction("isa/extensions/FP/SIZE#SIZE_SD"),
    )
    tree.load()


def test_extension_cannot_use_a_unit_it_does_not_depend_on(tree: Tree) -> None:
    sizes = """\
    name: SIZE
    sets:
      SIZE_S:
        - {size: isa/extensions/FP/SIZE#S, value: 0}
    """
    extension(tree, "fp", size=FP_SIZES)
    extension(tree, "vector", size=sizes)
    with pytest.raises(LoadError, match="belongs to FP, which VECTOR does not depend on"):
        tree.load()


def test_extension_cannot_use_a_register_group_of_a_unit_it_does_not_depend_on(tree: Tree) -> None:
    extension(tree, "fp", size=FP_SIZES)
    extension(tree, "vector", instruction=instruction("isa/SIZE#SIZE_LQ", fflags=False))
    with pytest.raises(LoadError, match="belongs to FP, which VECTOR does not depend on"):
        tree.load()


def test_size_names_are_unique_across_units(tree: Tree) -> None:
    extension(
        tree,
        "fp",
        size=FP_SIZES.replace("D: {title: Double, bytes: 8,", "Q: {title: Double, bytes: 8,").replace(
            "FP/SIZE#D", "FP/SIZE#Q"
        ),
    )
    with pytest.raises(LoadError, match="key Q in SizeName"):
        tree.load()


def test_only_a_size_of_fp_or_a_unit_that_depends_on_it_has_a_format(tree: Tree) -> None:
    extension(tree, "fp", size=FP_SIZES.replace(", format: binary64", ""))
    with pytest.raises(LoadError, match="D.format\n  Field required"):
        tree.load()


def test_a_base_size_has_no_format(tree: Tree) -> None:
    tree.replace("isa/size.yaml", "B: {title: Byte, bytes: 1}", "B: {title: Byte, bytes: 1, format: binary16}")
    with pytest.raises(LoadError, match="B.format\n  Extra inputs are not permitted"):
        tree.load()


def test_a_size_is_as_wide_as_its_format(tree: Tree) -> None:
    # The tree has no EA form of FP, so no form selects the size: the load checks every size that has a format.
    extension(tree, "fp", size=FP_SIZES.replace("bytes: 4, format: binary32", "bytes: 2, format: binary32"))
    with pytest.raises(LoadError, match=r"isa/extensions/fp/size\.yaml: (.|\n)*\bS\.format\n  Value error, .*\b16\b"):
        tree.load()


def test_size_set_row_can_point_at_a_size_of_another_unit(tree: Tree) -> None:
    sizes = """\
    name: SIZE
    sets:
      SIZE_SQ:
        - {size: isa/extensions/FP/SIZE#S, value: 0}
        - {size: isa/SIZE#Q, value: 1}
    """
    extension(tree, "fp", size=FP_SIZES)
    extension(tree, "other", unit="depends: [isa/extensions/FP]\n", size=sizes)
    spec = tree.load()
    rows = spec.extensions[1].content(SIZE).sets.label("SIZE_SQ").rows
    assert [(row.names()[0], row.target.bytes) for row in rows] == [("S", 4), ("Q", 8)]


def test_extension_directory_follows_figure_16_4(spec: IsaSpec) -> None:
    directory = spec.registry.get("isa/cpuid/classes/EXTENSION/EXTENSION_DIRECTORY")
    leaves = directory.discovery_leaves()
    bits = {unit.name: leaves[unit.availability.path] for unit in spec.extensions}
    assert bits == {"FP": 1, "FPTRANSA": 2, "VECTOR": 3, "VECTORFP": 4, "WAIT": 5, "CFI": 6}
    assert all(unit.availability.path == f"{FEATURES_PATH}#{unit.name}" for unit in spec.extensions)
    vectorfp = spec.extensions.label("VECTORFP")
    assert [dependency.get().name for dependency in vectorfp.depends] == ["VECTOR", "FP"]


def test_extensions_do_not_share_a_cpuid_bit(tree: Tree) -> None:
    extension(tree, "fp")
    extension(tree, "other", availability="FP")
    with pytest.raises(LoadError, match="key 0x1 in isa/cpuid/classes/EXTENSION"):
        tree.load()


def test_extension_needs_a_cpuid_bit(tree: Tree) -> None:
    extension(tree, "fp")
    tree.write("isa/extensions/fp/extension.yaml", "name: FP\ndescription: test\n")
    with pytest.raises(LoadError, match="fp/extension.yaml: .*\navailability\n  Field required"):
        tree.load()


def test_an_extension_depends_only_on_extensions(tree: Tree) -> None:
    """depends resolves before the units' contents are read, so a path to anything but an extension finds nothing."""
    extension(tree, "fp", unit="depends: [isa/SIZE]\n")
    with pytest.raises(LoadError, match="isa/extensions/FP: depends on isa/SIZE: no declaration at this path"):
        tree.load()


def test_every_availability_bit_belongs_to_an_extension(tree: Tree) -> None:
    extension(tree, "fp")
    availability_bits(tree, ["FP", "UNUSED"])
    with pytest.raises(LoadError, match="FEATURES#UNUSED: no extension declares this availability bit"):
        tree.load()


def test_availability_is_a_directory_predicate(tree: Tree) -> None:
    extension(tree, "fp")
    tree.replace(
        "isa/extensions/fp/extension.yaml",
        f"{FEATURES_PATH}#FP",
        "isa/cpuid/classes/BASE/BASE_INSTRUCTIONS/FEATURES#BF",
    )
    with pytest.raises(LoadError, match="is not a predicate of isa/cpuid/classes/EXTENSION/EXTENSION_DIRECTORY"):
        tree.load()


def test_base_has_no_cpuid(tree: Tree) -> None:
    tree.write("isa/base.yaml", f"name: BASE\ndescription: test\navailability: {FEATURES_PATH}#FP\n")
    with pytest.raises(LoadError, match="base.yaml: .*\navailability\n  Extra inputs are not permitted"):
        tree.load()


def test_size_set_rows_name_each_size_once(tree: Tree) -> None:
    sizes = FP_SIZES.replace("FP/SIZE#D, value: 1", "FP/SIZE#S, value: 1")
    extension(tree, "fp", size=sizes)
    with pytest.raises(LoadError, match="key S in isa/extensions/FP/SIZE#SIZE_SD names"):
        tree.load()


def test_an_extension_field_takes_only_reserved_bits(make_tree: MakeTree) -> None:
    # Open Question 3: an extension adds a field only in reserved bits of a base layout; bit 12 of FRAME_CONTROL is
    # SAVED_DFA.
    tree: Tree = make_tree()
    tree.replace("isa/extensions/cfi/event/frame.yaml", "L_____________", "_L____________")
    with pytest.raises(LoadError, match=r"bits 12\.\.12 of isa/event/FRAME#FRAME_CONTROL are not reserved"):
        tree.load()


def test_two_extensions_cannot_add_fields_in_the_same_bits(make_tree: MakeTree) -> None:
    # Open Question 3: once one extension adds a field in a reserved bit, the bit is no longer reserved.
    tree: Tree = make_tree()
    tree.write(
        "isa/extensions/fp/event/frame.yaml",
        """\
        name: FRAME_CONTROL
        augments: isa/event/FRAME#FRAME_CONTROL
        layout: "__________________________________________________M_____________"
        fields:
          M:
            name: SAVED_FP_STATE_MODIFIED
            kind: value
            state: isa/registers/HIDDEN/FP_STATE_MODIFIED
            description: "Prior FP_STATE_MODIFIED state."
        """,
    )
    with pytest.raises(LoadError, match=r"bits 13\.\.13 of isa/event/FRAME#FRAME_CONTROL are not reserved"):
        tree.load()


def test_cfi_names_the_landing_instructions(spec: IsaSpec) -> None:
    # U-262: CFILAND and BKPT pass the landing check.
    landing = spec.registry.get("isa/extensions/CFI/LANDING")
    assert [instruction.path for instruction in landing.instructions] == [
        "isa/instructions/BKPT",
        "isa/extensions/CFI/instructions/CFILAND",
    ]


def test_the_base_loads_without_cfi(make_tree: MakeTree) -> None:
    tree: Tree = make_tree(instructions=["bkpt"], extensions=())
    availability_bits(tree, [])
    loaded = tree.load()
    assert loaded.registry.get("isa/instructions/BKPT") is not None
    assert loaded.registry.get("isa/extensions/CFI/LANDING") is None
