import pathlib
from collections.abc import Callable

from bedrock.declaration.tree.node.collection import CollectionNode
from bedrock.declaration.tree.node.declaration import DeclarationNode
from bedrock.declaration.tree.node.declaration.file import FileDeclarationNode
from bedrock.declaration.tree.node.group import GroupNode
from bedrock.declaration.tree.placement import Placement
from bedrock.declaration.tree.root import NodeRoot
from bedrock.declaration.unparsed import Unparsed

WriteFiles = Callable[[dict[str, str]], pathlib.Path]
AddExtension = Callable[[str], DeclarationNode]


class Frame(FileDeclarationNode[Unparsed]):
    file_name = "frame.yaml"
    merges = True


class EventClass(DeclarationNode[Unparsed]):
    file_name = "class.yaml"
    merges = True


class EventClasses(CollectionNode):
    directory_name = "classes"
    list_file = "class.yaml"
    element = EventClass
    addressed = True


class Event(GroupNode):
    directory_name = "event"
    contents = (Frame, EventClasses)


class Isa(GroupNode):
    directory_name = "isa"


def test_group_holds_what_its_directory_declares(write_files: WriteFiles, isa: GroupNode) -> None:
    directory = write_files(
        {
            "isa/event/frame.yaml": "align: 16\n",
            "isa/event/classes/class.yaml": "- EXCEPTION\n",
            "isa/event/classes/EXCEPTION/class.yaml": "value: 0\n",
        }
    )
    Event.load_into(Placement(directory / "isa", None, isa.owner), isa)
    event = isa.get_child("event")
    assert event is not None
    assert [str(child.compute_path()) for child in event.children] == ["isa/event/frame", "isa/event/classes"]


def test_top_group_starts_a_path(write_files: WriteFiles) -> None:
    root = NodeRoot()
    Isa.load_into(Placement(write_files({"isa/size.yaml": "sizes: []\n"}), None, root), root)
    isa = root.get_child("isa")
    assert isa is not None
    assert str(isa.compute_path()) == "isa"


def test_extension_group_passes_the_base_group_to_what_it_holds(
    write_files: WriteFiles, isa: GroupNode, add_extension: AddExtension
) -> None:
    directory = write_files(
        {
            "isa/event/classes/class.yaml": "- EXCEPTION\n",
            "isa/event/classes/EXCEPTION/class.yaml": "value: 0\n",
            "isa/extensions/CFI/event/classes/class.yaml": "- EXCEPTION\n",
        }
    )
    Event.load_into(Placement(directory / "isa", None, isa.owner), isa)
    cfi = add_extension("CFI")
    Event.load_into(Placement(directory / "isa/extensions/CFI", isa, cfi.owner), cfi)
    classes = isa.find_child("event", inner=False).find_child("classes", inner=False)
    assert [child.name for child in classes.children] == ["EXCEPTION"]


def test_missing_directory_adds_nothing(write_files: WriteFiles, isa: GroupNode) -> None:
    Event.load_into(Placement(write_files({}) / "isa", None, isa.owner), isa)
    assert isa.children == ()
