import pathlib
from collections.abc import Callable

from bedrock.declaration.tree.node.declaration import DeclarationNode
from bedrock.declaration.tree.node.declaration.file import FileDeclarationNode
from bedrock.declaration.tree.node.group import GroupNode
from bedrock.declaration.tree.placement import Placement
from bedrock.declaration.unparsed import Unparsed

WriteFiles = Callable[[dict[str, str]], pathlib.Path]
AddExtension = Callable[[str], DeclarationNode]


class Size(FileDeclarationNode[Unparsed]):
    file_name = "size.yaml"


class Frame(FileDeclarationNode[Unparsed]):
    file_name = "frame.yaml"
    merges = True


def test_file_declaration_is_named_after_its_file(write_files: WriteFiles, isa: GroupNode) -> None:
    directory = write_files({"isa/size.yaml": "sizes: []\n"})
    Size.load_into(Placement(directory / "isa", None, isa.owner), isa)
    size = isa.get_child("size")
    assert isinstance(size, Size)
    assert (str(size.compute_path()), [s.file for s in size.sources]) == ("isa/size", [directory / "isa/size.yaml"])


def test_extension_file_of_a_merging_class_adds_to_the_base_declaration(
    write_files: WriteFiles, isa: GroupNode, add_extension: AddExtension
) -> None:
    directory = write_files({"isa/frame.yaml": "align: 16\n", "isa/extensions/CFI/frame.yaml": "slots: []\n"})
    Frame.load_into(Placement(directory / "isa", None, isa.owner), isa)
    cfi = add_extension("CFI")
    Frame.load_into(Placement(directory / "isa/extensions/CFI", isa, cfi.owner), cfi)
    frame = isa.get_child("frame")
    assert isinstance(frame, Frame)
    assert [s.file for s in frame.sources] == [
        directory / "isa/frame.yaml",
        directory / "isa/extensions/CFI/frame.yaml",
    ]
    assert cfi.children == ()


def test_extension_file_of_a_class_that_does_not_merge_stands_apart(
    write_files: WriteFiles, isa: GroupNode, add_extension: AddExtension
) -> None:
    directory = write_files({"isa/size.yaml": "sizes: []\n", "isa/extensions/FP/size.yaml": "sizes: []\n"})
    Size.load_into(Placement(directory / "isa", None, isa.owner), isa)
    fp = add_extension("FP")
    Size.load_into(Placement(directory / "isa/extensions/FP", isa, fp.owner), fp)
    size = fp.get_child("size")
    assert isinstance(size, Size)
    assert str(size.compute_path()) == "isa/extensions/FP/size"


def test_missing_file_adds_nothing(write_files: WriteFiles, isa: GroupNode) -> None:
    Size.load_into(Placement(write_files({}) / "isa", None, isa.owner), isa)
    assert isa.children == ()
