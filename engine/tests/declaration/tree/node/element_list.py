import pathlib
import re
from collections.abc import Callable

import pytest

from bedrock.declaration.tree.node import Node
from bedrock.declaration.tree.node.collection import CollectionNode
from bedrock.declaration.tree.node.declaration import DeclarationNode
from bedrock.declaration.tree.node.declaration.array_index import ArrayIndex
from bedrock.declaration.tree.node.element_list import ElementListMixin
from bedrock.declaration.tree.node.group import GroupNode
from bedrock.declaration.tree.placement import Placement
from bedrock.declaration.unparsed import Unparsed

WriteFiles = Callable[[dict[str, str]], pathlib.Path]
AddExtension = Callable[[str], DeclarationNode]


class Register(DeclarationNode[Unparsed]):
    file_name = "register.yaml"
    merges = True


class RegisterGroup(ElementListMixin, DeclarationNode[Unparsed]):
    file_name = "group.yaml"
    merges = True
    list_file = "register.yaml"
    element = Register


class OwningExtension(DeclarationNode):
    owns_contents = True


class Format(DeclarationNode[Unparsed]):
    file_name = "format.yaml"


class Formats(CollectionNode):
    directory_name = "formats"
    list_file = "format.yaml"
    element = Format
    addressed = True


class RegisterGroups(CollectionNode):
    directory_name = "registers"
    list_file = "register.yaml"
    element = RegisterGroup
    addressed = True
    contents = (Formats,)


class StateRecord(DeclarationNode[Unparsed]):
    file_name = "state_record.yaml"


class StateRecords(CollectionNode):
    directory_name = "state_records"
    list_file = "state_record.yaml"
    element = StateRecord
    addressed = True


BASE_REGISTERS = {
    "isa/registers/register.yaml": "- GENERAL\n- STATE\n",
    "isa/registers/GENERAL/group.yaml": "title: general-purpose registers\n",
    "isa/registers/GENERAL/register.yaml": "- R0\n",
    "isa/registers/GENERAL/R0/register.yaml": "encoding: 0\n",
    "isa/registers/STATE/group.yaml": "title: state registers\n",
    "isa/registers/STATE/register.yaml": "- FLAGS\n",
    "isa/registers/STATE/FLAGS/register.yaml": "encoding: none\n",
    "isa/registers/formats/format.yaml": "- SEGMENT\n",
    "isa/registers/formats/SEGMENT/format.yaml": "title: segment register value\n",
}
SEGMENT_REGISTERS = {
    "isa/registers/register.yaml": "- SEGMENT\n",
    "isa/registers/SEGMENT/group.yaml": "title: segment registers\n",
    "isa/registers/SEGMENT/register.yaml": "- CS\n- GS{n}\n",
    "isa/registers/SEGMENT/CS/register.yaml": "encoding: 0\n",
}


def find(start: Node, path: str) -> DeclarationNode:
    node = start
    for part in path.split("/"):
        node = node.find_child(part, inner=False)
    assert isinstance(node, DeclarationNode)
    return node


def test_elements_follow_the_list_and_keep_their_files(write_files: WriteFiles, isa: GroupNode) -> None:
    directory = write_files(BASE_REGISTERS)
    RegisterGroups.load_into(Placement(directory / "isa", None, isa.owner), isa)
    registers = isa.get_child("registers")
    assert registers is not None
    assert [child.name for child in registers.children] == ["GENERAL", "STATE", "formats"]
    assert [s.file for s in find(isa, "registers/GENERAL").sources] == [directory / "isa/registers/GENERAL/group.yaml"]


def test_declaration_with_a_list_holds_its_elements_directly(write_files: WriteFiles, isa: GroupNode) -> None:
    RegisterGroups.load_into(Placement(write_files(BASE_REGISTERS) / "isa", None, isa.owner), isa)
    general = find(isa, "registers/GENERAL")
    assert [child.name for child in general.children] == ["R0"]
    assert str(find(general, "R0").compute_path()) == "isa/registers/GENERAL/R0"


def test_declaration_without_a_list_holds_no_elements(write_files: WriteFiles, isa: GroupNode) -> None:
    directory = write_files(
        {"isa/registers/register.yaml": "- EMPTY\n", "isa/registers/EMPTY/group.yaml": "title: no registers\n"}
    )
    RegisterGroups.load_into(Placement(directory / "isa", None, isa.owner), isa)
    assert find(isa, "registers/EMPTY").children == ()


def test_listed_element_without_a_file_is_rejected(write_files: WriteFiles, isa: GroupNode) -> None:
    directory = write_files({"isa/state_records/state_record.yaml": "- USER\n"})
    with pytest.raises(ValueError, match="does not exist"):
        StateRecords.load_into(Placement(directory / "isa", None, isa.owner), isa)


@pytest.mark.parametrize("listing", ["USER\n", "- 7\n"], ids=["not a list", "not a name"])
def test_malformed_list_file_is_rejected(write_files: WriteFiles, isa: GroupNode, listing: str) -> None:
    directory = write_files({"isa/state_records/state_record.yaml": listing})
    with pytest.raises(ValueError, match=re.escape(str(directory / "isa/state_records/state_record.yaml"))):
        StateRecords.load_into(Placement(directory / "isa", None, isa.owner), isa)


def test_extension_element_of_a_merging_class_joins_the_base_element(
    write_files: WriteFiles, isa: GroupNode, add_extension: AddExtension
) -> None:
    directory = write_files(
        BASE_REGISTERS
        | {
            "isa/extensions/FP/registers/register.yaml": "- STATE\n",
            "isa/extensions/FP/registers/STATE/register.yaml": "- FFLAGS\n",
            "isa/extensions/FP/registers/STATE/FFLAGS/register.yaml": "encoding: none\n",
        }
    )
    RegisterGroups.load_into(Placement(directory / "isa", None, isa.owner), isa)
    fp = add_extension("FP")
    RegisterGroups.load_into(Placement(directory / "isa/extensions/FP", isa, fp.owner), fp)
    assert str(find(isa, "registers/STATE/FFLAGS").compute_path()) == "isa/registers/STATE/FFLAGS"


def test_extension_file_for_a_base_element_adds_to_its_sources(
    write_files: WriteFiles, isa: GroupNode, add_extension: AddExtension
) -> None:
    directory = write_files(
        BASE_REGISTERS
        | {
            "isa/extensions/CFI/registers/register.yaml": "- STATE\n",
            "isa/extensions/CFI/registers/STATE/group.yaml": "title: more state\n",
        }
    )
    RegisterGroups.load_into(Placement(directory / "isa", None, isa.owner), isa)
    cfi = add_extension("CFI")
    RegisterGroups.load_into(Placement(directory / "isa/extensions/CFI", isa, cfi.owner), cfi)
    assert [s.file for s in find(isa, "registers/STATE").sources] == [
        directory / "isa/registers/STATE/group.yaml",
        directory / "isa/extensions/CFI/registers/STATE/group.yaml",
    ]


def test_extension_element_of_a_new_name_stands_in_the_extension(
    write_files: WriteFiles, isa: GroupNode, add_extension: AddExtension
) -> None:
    directory = write_files(
        BASE_REGISTERS
        | {
            "isa/extensions/FP/registers/register.yaml": "- FLOAT\n",
            "isa/extensions/FP/registers/FLOAT/group.yaml": "title: floating-point registers\n",
        }
    )
    RegisterGroups.load_into(Placement(directory / "isa", None, isa.owner), isa)
    fp = add_extension("FP")
    RegisterGroups.load_into(Placement(directory / "isa/extensions/FP", isa, fp.owner), fp)
    assert str(find(fp, "registers/FLOAT").compute_path()) == "isa/extensions/FP/registers/FLOAT"


def test_extension_element_of_a_class_that_does_not_merge_stands_apart(
    write_files: WriteFiles, isa: GroupNode, add_extension: AddExtension
) -> None:
    directory = write_files(
        {
            "isa/state_records/state_record.yaml": "- USER\n",
            "isa/state_records/USER/state_record.yaml": "align: 64\n",
            "isa/extensions/FP/state_records/state_record.yaml": "- USER\n",
            "isa/extensions/FP/state_records/USER/state_record.yaml": "align: 64\n",
        }
    )
    StateRecords.load_into(Placement(directory / "isa", None, isa.owner), isa)
    fp = add_extension("FP")
    StateRecords.load_into(Placement(directory / "isa/extensions/FP", isa, fp.owner), fp)
    assert str(find(fp, "state_records/USER").compute_path()) == "isa/extensions/FP/state_records/USER"
    assert [s.file for s in find(isa, "state_records/USER").sources] == [
        directory / "isa/state_records/USER/state_record.yaml"
    ]


def test_other_node_classes_in_the_directory_load_after_the_elements(write_files: WriteFiles, isa: GroupNode) -> None:
    RegisterGroups.load_into(Placement(write_files(BASE_REGISTERS) / "isa", None, isa.owner), isa)
    assert str(find(isa, "registers/formats/SEGMENT").compute_path()) == "isa/registers/formats/SEGMENT"


def test_extension_element_named_like_a_base_node_of_another_class_stands_apart(
    write_files: WriteFiles, isa: GroupNode, add_extension: AddExtension
) -> None:
    directory = write_files(
        BASE_REGISTERS
        | {
            "isa/extensions/FP/registers/register.yaml": "- formats\n",
            "isa/extensions/FP/registers/formats/group.yaml": "title: a group named like the base formats\n",
        }
    )
    RegisterGroups.load_into(Placement(directory / "isa", None, isa.owner), isa)
    fp = add_extension("FP")
    RegisterGroups.load_into(Placement(directory / "isa/extensions/FP", isa, fp.owner), fp)
    assert str(find(fp, "registers/formats").compute_path()) == "isa/extensions/FP/registers/formats"


SEGMENT_ARRAY = "array:\n  n:\n    start: 0\n    end: 4\nencoding_base: 3\n"


def test_array_element_expands_to_one_element_for_each_value(write_files: WriteFiles, isa: GroupNode) -> None:
    directory = write_files(SEGMENT_REGISTERS | {"isa/registers/SEGMENT/GS{n}/register.yaml": SEGMENT_ARRAY})
    RegisterGroups.load_into(Placement(directory / "isa", None, isa.owner), isa)
    assert [child.name for child in find(isa, "registers/SEGMENT").children] == [
        "CS",
        "GS0",
        "GS1",
        "GS2",
        "GS3",
        "GS4",
    ]
    gs2 = find(isa, "registers/SEGMENT/GS2")
    assert (gs2.array_index, [s.file for s in gs2.sources]) == (
        ArrayIndex("n", 2, 0),
        [directory / "isa/registers/SEGMENT/GS{n}/register.yaml"],
    )


@pytest.mark.parametrize(
    "array",
    [
        pytest.param("array:\n  n:\n    start: 1\n", id="no end"),
        pytest.param("array:\n  m:\n    start: 0\n    end: 4\n", id="other variable"),
        pytest.param("encoding_base: 3\n", id="no array"),
        pytest.param("array:\n  n: x\n", id="not a set"),
    ],
)
def test_malformed_array_is_rejected(write_files: WriteFiles, isa: GroupNode, array: str) -> None:
    directory = write_files(SEGMENT_REGISTERS | {"isa/registers/SEGMENT/GS{n}/register.yaml": array})
    with pytest.raises(ValueError, match=re.escape(str(directory / "isa/registers/SEGMENT/GS{n}/register.yaml"))):
        RegisterGroups.load_into(Placement(directory / "isa", None, isa.owner), isa)


def test_array_name_with_two_variables_is_rejected(write_files: WriteFiles, isa: GroupNode) -> None:
    directory = write_files(
        SEGMENT_REGISTERS
        | {
            "isa/registers/SEGMENT/register.yaml": "- CS\n- GS{n}{m}\n",
            "isa/registers/SEGMENT/GS{n}{m}/register.yaml": "array:\n  n: 0\n  m: 1\n",
        }
    )
    with pytest.raises(ValueError, match="one variable"):
        RegisterGroups.load_into(Placement(directory / "isa", None, isa.owner), isa)


def test_array_without_a_declaration_is_rejected(write_files: WriteFiles, isa: GroupNode) -> None:
    with pytest.raises(ValueError, match="has no values"):
        RegisterGroups.load_into(Placement(write_files(SEGMENT_REGISTERS) / "isa", None, isa.owner), isa)


def test_array_elements_share_one_document_without_the_array_key(write_files: WriteFiles, isa: GroupNode) -> None:
    directory = write_files(SEGMENT_REGISTERS | {"isa/registers/SEGMENT/GS{n}/register.yaml": SEGMENT_ARRAY})
    RegisterGroups.load_into(Placement(directory / "isa", None, isa.owner), isa)
    first = find(isa, "registers/SEGMENT/GS0").sources[0].document
    assert find(isa, "registers/SEGMENT/GS4").sources[0].document is first
    assert isinstance(first, dict)
    assert "array" not in first
    assert first["encoding_base"] == 3


def test_source_records_the_owner_that_placed_it(
    write_files: WriteFiles, isa: GroupNode, addressed: type[CollectionNode]
) -> None:
    directory = write_files(
        BASE_REGISTERS
        | {
            "isa/extensions/CFI/registers/register.yaml": "- STATE\n",
            "isa/extensions/CFI/registers/STATE/group.yaml": "title: more state\n",
        }
    )
    RegisterGroups.load_into(Placement(directory / "isa", None, isa.owner), isa)
    cfi = OwningExtension("CFI", addressed("extensions", isa))
    RegisterGroups.load_into(Placement(directory / "isa/extensions/CFI", isa, cfi.owner), cfi)
    state = find(isa, "registers/STATE")
    assert state.sources[1].owner is cfi
    assert state.owner is not cfi


@pytest.mark.parametrize("text", [pytest.param("", id="empty"), pytest.param("- 1\n", id="list")])
def test_array_file_that_is_not_a_mapping_is_rejected(write_files: WriteFiles, isa: GroupNode, text: str) -> None:
    directory = write_files(SEGMENT_REGISTERS | {"isa/registers/SEGMENT/GS{n}/register.yaml": text})
    with pytest.raises(ValueError, match="mapping"):
        RegisterGroups.load_into(Placement(directory / "isa", None, isa.owner), isa)
