"""The node trees of the whole specification: the base module with every extension, the ELF ABI and the C ABI.

The entry points take loaded declarations (ADR 0058), so these tests load the nine starting points themselves, as a
generator would. A failure case copies the specification, edits one file and builds the trees of the copy.
"""

import shutil
from collections.abc import Callable, Iterator
from pathlib import Path

import pytest
from pydantic import ValidationError

import bedrock.c_abi.declaration.specification
import bedrock.c_abi.node.specification
import bedrock.c_abi.node.types
import bedrock.cfi.declaration.module
import bedrock.cfi.node.module
import bedrock.elf.declaration.specification
import bedrock.elf.node.specification
import bedrock.fp.declaration.module
import bedrock.fp.node.module
import bedrock.fptransa.declaration.module
import bedrock.fptransa.node.module
import bedrock.isa.declaration.module.extension
import bedrock.isa.declaration.module.main
import bedrock.isa.node.module.extension
import bedrock.isa.node.module.main
import bedrock.vector.declaration.module
import bedrock.vector.node.module
import bedrock.vectorfp.declaration.module
import bedrock.vectorfp.node.module
from bedrock.declaration.main import load
from bedrock.declaration.reference import SpecificationReferenceDeclaration
from bedrock.isa.node.extension_addition import ExtensionAdditionNode
from bedrock.isa.node.register.main import RegisterNode
from bedrock.node.error import SpecificationTreeError
from bedrock.node.file import NodeFile
from bedrock.node.reference import NodeReference
from bedrock.node.reference_error import SpecificationReferenceError
from bedrock.node.tree import SpecificationTree
from tests.specification import SPECIFICATION

SPECIFICATIONS = ("isa", "elf", "c/abi")


def additions(isa: Path) -> list[ExtensionAdditionNode]:
    """The node of what each extension adds, in the list order of `isa/extensions/extension.yaml`."""
    extensions = isa / "extensions"
    return [
        bedrock.fp.node.module.ModuleNode.of(
            load(bedrock.fp.declaration.module.ModuleDeclaration, extensions / "FP"), "FP", extensions / "FP"
        ),
        bedrock.fptransa.node.module.ModuleNode.of(
            load(bedrock.fptransa.declaration.module.ModuleDeclaration, extensions / "FPTRANSA"),
            "FPTRANSA",
            extensions / "FPTRANSA",
        ),
        bedrock.vector.node.module.ModuleNode.of(
            load(bedrock.vector.declaration.module.ModuleDeclaration, extensions / "VECTOR"),
            "VECTOR",
            extensions / "VECTOR",
        ),
        bedrock.vectorfp.node.module.ModuleNode.of(
            load(bedrock.vectorfp.declaration.module.ModuleDeclaration, extensions / "VECTORFP"),
            "VECTORFP",
            extensions / "VECTORFP",
        ),
        bedrock.isa.node.module.extension.ModuleExtensionNode.of(
            load(bedrock.isa.declaration.module.extension.ModuleExtensionDeclaration, extensions / "WAIT"),
            "WAIT",
            extensions / "WAIT",
        ),
        bedrock.cfi.node.module.ModuleNode.of(
            load(bedrock.cfi.declaration.module.ModuleDeclaration, extensions / "CFI"), "CFI", extensions / "CFI"
        ),
    ]


def isa_tree(root: Path, extensions: list[ExtensionAdditionNode] | None = None) -> SpecificationTree:
    """The tree of `isa` under `root`, with `extensions` or every extension."""
    isa = root / "isa"
    declaration = load(bedrock.isa.declaration.module.main.ModuleDeclaration, isa)
    return bedrock.isa.node.module.main.ModuleNode.build_tree(
        declaration, isa, additions(isa) if extensions is None else extensions
    )


def whole_tree(root: Path) -> SpecificationTree:
    """The trees of `isa`, `elf` and `c/abi` under `root`, one built on the other."""
    elf, c_abi = root / "elf", root / "c/abi"
    tree = bedrock.elf.node.specification.SpecificationNode.build_tree(
        load(bedrock.elf.declaration.specification.SpecificationDeclaration, elf), elf, isa_tree(root)
    )
    return bedrock.c_abi.node.specification.SpecificationNode.build_tree(
        load(bedrock.c_abi.declaration.specification.SpecificationDeclaration, c_abi), c_abi, tree
    )


def reference(text: str) -> SpecificationReferenceDeclaration:
    """The reference `isa/<path>` written as `text` after `isa/`, with no members."""
    return SpecificationReferenceDeclaration(spec="isa", path=tuple(text.split("/")), members=())


@pytest.fixture
def copy(tmp_path: Path) -> Path:
    """A copy of the YAML files of the specification, without the engines."""
    for spec in SPECIFICATIONS:
        shutil.copytree(
            SPECIFICATION / spec,
            tmp_path / spec,
            ignore=lambda directory, names: [name for name in names if name in {"engine", "chapters"}],
        )
    return tmp_path


def edit(root: Path, file: str, old: str, new: str) -> None:
    """Replace the one `old` in the file `file` under `root` with `new`."""
    path = root / file
    text = path.read_text()
    assert text.count(old) == 1, f"{old!r} is not written once in {file}"
    path.write_text(text.replace(old, new))


def failures(root: Path, build: Callable[[Path], SpecificationTree]) -> tuple[str, set[tuple[str, str]]]:
    """The message of the error that building the trees under `root` with `build` raises, and each failing file under
    `root` with the kind of its failure."""
    with pytest.raises(SpecificationTreeError) as caught:
        build(root)
    errors = [error for error in caught.value.exceptions if isinstance(error, ValidationError)]
    assert len(errors) == len(caught.value.exceptions)
    found = {
        (str(Path(error.title).relative_to(root)), str(detail["type"])) for error in errors for detail in error.errors()
    }
    return caught.value.message, found


def test_the_whole_specification_builds_and_every_file_has_one_place() -> None:
    tree = whole_tree(SPECIFICATION)
    places: dict[Path, set[Path]] = {}
    files: dict[Path, NodeFile] = {}
    for spec in SPECIFICATIONS:
        for node in tree.walk(spec):
            for file in node.files:
                places.setdefault(file.path, set()).add(node.directory)
                files[file.path] = file
    assert len([path for path in files if path.suffix == ".yaml"]) == 885
    # A template register's file is held by the register of each number, all at the template's directory.
    assert all(len(directories) == 1 for directories in places.values())
    references = sum(len(file.declaration.references) for file in files.values())
    assert references == 4719
    assert len(tree.resolved) == references


def test_a_built_tree_refuses_every_change() -> None:
    tree = whole_tree(SPECIFICATION)
    nodes = [node for spec in ("isa", "elf", "c/abi") for node in tree.walk(spec)]
    root = tree.find_root("isa", bedrock.isa.node.module.main.ModuleNode)
    nodes.extend(extension.addition for extension in root.extensions.items.values())
    for node in nodes:
        with pytest.raises(AttributeError):
            node.name = "changed"


def test_an_augmented_register_is_found_by_the_base_path_only() -> None:
    tree = isa_tree(SPECIFICATION)
    vstatus = tree.look_up(reference("registers/STATE/VSTATUS"))
    assert isinstance(vstatus, RegisterNode)
    assert vstatus.module == SPECIFICATION / "isa/extensions/VECTOR"
    with pytest.raises(SpecificationReferenceError):
        tree.look_up(reference("extensions/VECTOR/registers/STATE"))


def test_a_template_register_is_one_node_for_each_number() -> None:
    tree = isa_tree(SPECIFICATION)
    assert isinstance(tree.look_up(reference("registers/GENERAL/R15")), RegisterNode)
    with pytest.raises(SpecificationReferenceError):
        tree.look_up(reference("registers/GENERAL/R16"))


def test_an_extension_reference_is_seen_only_from_the_modules_that_see_the_extension() -> None:
    tree = isa_tree(SPECIFICATION)
    fadd = reference("extensions/FP/instructions/FADD")
    tree.look_up(fadd)
    tree.look_up(fadd, tree.find_scope(SPECIFICATION / "isa/extensions/FPTRANSA"))
    with pytest.raises(SpecificationReferenceError) as caught:
        tree.look_up(fadd, tree.find_scope(None))
    assert caught.value.kind == "reference_scope"


# Each case: the file to edit, the text in it and what replaces it, and the failures the trees then raise.
CASES: dict[str, tuple[str, str, str, set[tuple[str, str]]]] = {
    "unresolved": (
        "isa/extensions/CFI/landing.yaml",
        "!ref isa/instructions/BKPT",
        "!ref isa/instructions/BKPTX",
        {("isa/extensions/CFI/landing.yaml", "reference_unresolved")},
    ),
    "member": (
        "isa/ea/EA/profile.yaml",
        "!ref isa/event/EXCEPTION/INVALID_ADDRESSING_FORM",
        "!ref isa/event/EXCEPTION/INVALID_ADDRESSING_FORM#X",
        {("isa/ea/EA/profile.yaml", "reference_member")},
    ),
    "kind": (
        "isa/ea/EA/profile.yaml",
        "!ref isa/event/EXCEPTION/INVALID_ADDRESSING_FORM",
        "!ref isa/registers/STATE",
        {("isa/ea/EA/profile.yaml", "reference_kind")},
    ),
    "scope": (
        "isa/extensions/CFI/landing.yaml",
        "!ref isa/instructions/BKPT",
        "!ref isa/extensions/FP/instructions/FADD",
        {("isa/extensions/CFI/landing.yaml", "reference_scope")},
    ),
    "flags": (
        "isa/instructions/INCF/instruction.yaml",
        "    Z: computed",
        "    ZZ: computed",
        {("isa/instructions/INCF/instruction.yaml", "flag_name")},
    ),
    "fflags": (
        "isa/extensions/FP/instructions/FADD/instruction.yaml",
        "    NV: accrued",
        "    NVX: accrued",
        {("isa/extensions/FP/instructions/FADD/instruction.yaml", "flag_name")},
    ),
    "alias": (
        "isa/instructions/REPcc/instruction.yaml",
        "    value: T\n",
        "    value: TX\n",
        {("isa/instructions/REPcc/instruction.yaml", "table_name")},
    ),
    "allowed": (
        "isa/instructions/ADD/instruction.yaml",
        "allowed: [W, L, Q]",
        "allowed: [W, L, X]",
        {("isa/instructions/ADD/instruction.yaml", "table_name")},
    ),
    "excluded": (
        "isa/instructions/REPcc/instruction.yaml",
        "excluded: [F]",
        "excluded: [FX]",
        {("isa/instructions/REPcc/instruction.yaml", "table_name")},
    ),
    "stack slot": (
        "isa/stack_records/NEAR_RETURN/stack_record.yaml",
        "  - register: !ref isa/registers/SPECIAL/PC\n",
        "  - register: !ref isa/registers/SPECIAL/PC\n  - register: !ref isa/registers/SPECIAL/PC\n",
        {("isa/stack_records/NEAR_RETURN/stack_record.yaml", "slot_repeated")},
    ),
    "presence": (
        "isa/extensions/FP/state_records/USER/state_record.yaml",
        "slots: FFLAGS",
        "slots: FFLAGSX",
        {("isa/extensions/FP/state_records/USER/state_record.yaml", "slot_unresolved")},
    ),
    "member set": (
        "isa/extensions/FP/state_records/USER/state_record.yaml",
        "end: F15\n  - registers",
        "end: F16\n  - registers",
        # The range then names no register, so the presence field's range of slots names none either.
        {
            ("isa/extensions/FP/state_records/USER/state_record.yaml", "member_unresolved"),
            ("isa/extensions/FP/state_records/USER/state_record.yaml", "slot_unresolved"),
        },
    ),
    # EVENT_INFO's pattern writes the bit the fragment names.
    "frame slot": (
        "isa/extensions/CFI/event/frame.yaml",
        "!ref isa/event/frame#FRAME_CONTROL",
        "!ref isa/event/frame#EVENT_INFO",
        {("isa/extensions/CFI/event/frame.yaml", "augment_layout")},
    ),
    "frame slot kind": (
        "isa/extensions/CFI/event/frame.yaml",
        "!ref isa/event/frame#FRAME_CONTROL",
        "!ref isa/event/frame#SAVED_PC",
        {("isa/extensions/CFI/event/frame.yaml", "reference_kind")},
    ),
    "fragment bits": (
        "isa/extensions/CFI/control_registers/UINFO/control_register.yaml",
        '"_______________________________L________________________________"',
        '"________________________________L_______________________________"',
        {("isa/extensions/CFI/control_registers/UINFO/control_register.yaml", "augment_layout")},
    ),
    "augment kind": (
        "isa/extensions/VECTOR/registers/STATE/group.yaml",
        "augments: !ref isa/registers/STATE",
        "augments: !ref isa/registers",
        {("isa/extensions/VECTOR/registers/STATE/group.yaml", "reference_kind")},
    ),
    "cycle": (
        "isa/extensions/FP/extension.yaml",
        "description: Floating-point instructions.\n",
        "description: Floating-point instructions.\ndepends:\n  - !ref isa/extensions/FPTRANSA\n",
        {
            ("isa/extensions/FP/extension.yaml", "extension_cycle"),
            ("isa/extensions/FPTRANSA/extension.yaml", "extension_cycle"),
        },
    ),
    "dwarf": (
        "elf/dwarf.yaml",
        "range: {start: FLAGS, end: STATUS}",
        "range: {start: FLAGS, end: STATUSX}",
        {("elf/dwarf.yaml", "member_unresolved")},
    ),
    "C type": (
        "c/abi/helpers/__addtf3/helper.yaml",
        'returns: "_Float128"',
        'returns: "_Float129"',
        {("c/abi/helpers/__addtf3/helper.yaml", "c_type_unresolved")},
    ),
}


@pytest.mark.parametrize("case", CASES)
def test_a_failure_is_in_the_file_that_has_it(copy: Path, case: str) -> None:
    file, old, new, expected = CASES[case]
    edit(copy, file, old, new)
    assert failures(copy, whole_tree)[1] == expected


def test_a_name_an_augmentation_repeats_fails_in_its_list_file(copy: Path) -> None:
    state = copy / "isa/extensions/VECTOR/registers/STATE"
    edit(copy, "isa/extensions/VECTOR/registers/STATE/register.yaml", "- VSTATUS", "- FLAGS")
    (state / "VSTATUS").rename(state / "FLAGS")
    assert failures(copy, isa_tree)[1] == {("isa/extensions/VECTOR/registers/STATE/register.yaml", "augment_repeated")}


def test_a_stage_that_fails_stops_the_stages_after_it(copy: Path) -> None:
    edit(copy, "isa/extensions/VECTOR/registers/STATE/group.yaml", "!ref isa/registers/STATE", "!ref isa/registers")
    edit(copy, "isa/extensions/CFI/landing.yaml", "!ref isa/instructions/BKPT", "!ref isa/instructions/BKPTX")
    message, found = failures(copy, isa_tree)
    assert message == "extensions under isa do not join the base module"
    assert found == {("isa/extensions/VECTOR/registers/STATE/group.yaml", "reference_kind")}


def test_every_listed_extension_has_what_it_adds() -> None:
    extensions = [addition for addition in additions(SPECIFICATION / "isa") if addition.name != "WAIT"]
    assert failures(SPECIFICATION, lambda root: isa_tree(root, extensions))[1] == {
        ("isa/extensions/WAIT/extension.yaml", "extension_addition")
    }


def test_a_reference_no_node_states_fails(monkeypatch: pytest.MonkeyPatch) -> None:
    def no_references(self: bedrock.c_abi.node.types.CTypesNode) -> Iterator[NodeReference]:
        return iter(())

    monkeypatch.setattr(bedrock.c_abi.node.types.CTypesNode, "references", property(no_references))
    assert failures(SPECIFICATION, whole_tree)[1] == {("c/abi/types.yaml", "reference_unchecked")}


def test_two_registers_with_one_role_fail_in_both_files(copy: Path) -> None:
    edit(copy, "isa/extensions/FP/registers/STATE/FFLAGS/register.yaml", "role: fflags", "role: flags")
    found = failures(copy, isa_tree)[1]
    assert {
        ("isa/registers/STATE/FLAGS/register.yaml", "role_repeated"),
        ("isa/extensions/FP/registers/STATE/FFLAGS/register.yaml", "role_repeated"),
    } <= found
    # With no register of one role and two of the other, every instruction with `flags` or `fflags` fails too.
    assert {kind for _, kind in found} == {"role_repeated", "flag_register"}
