import pathlib
from collections.abc import Callable

from bedrock.declaration.tree.node.collection import CollectionNode
from bedrock.declaration.tree.node.declaration import DeclarationNode
from bedrock.declaration.tree.node.group import GroupNode
from bedrock.declaration.tree.placement import Placement
from bedrock.declaration.unparsed import Unparsed

WriteFiles = Callable[[dict[str, str]], pathlib.Path]


class Form(DeclarationNode[Unparsed]):
    file_name = "form.yaml"


class Forms(CollectionNode):
    directory_name = "forms"
    list_file = "form.yaml"
    element = Form
    addressed = False


class Profile(DeclarationNode[Unparsed]):
    file_name = "profile.yaml"
    contents = (Forms,)


class Profiles(CollectionNode):
    directory_name = "ea"
    list_file = "profile.yaml"
    element = Profile
    addressed = True


EA = {
    "isa/ea/profile.yaml": "- EA\n",
    "isa/ea/EA/profile.yaml": "compact_bits: 7\n",
    "isa/ea/EA/forms/form.yaml": "- ABS\n",
    "isa/ea/EA/forms/ABS/form.yaml": "role: absolute\n",
}


def test_collection_without_a_list_adds_no_node(write_files: WriteFiles, isa: GroupNode) -> None:
    Profiles.load_into(
        Placement(write_files({"isa/ea/EA/profile.yaml": "compact_bits: 7\n"}) / "isa", None, isa.owner), isa
    )
    assert isa.children == ()


def test_unaddressed_collection_lets_a_path_name_its_elements(write_files: WriteFiles, isa: GroupNode) -> None:
    Profiles.load_into(Placement(write_files(EA) / "isa", None, isa.owner), isa)
    form = isa.find_child("ea", inner=False).find_child("EA", inner=False).find_child("ABS", inner=False)
    assert str(form.compute_path()) == "isa/ea/EA/ABS"


def test_collection_loaded_twice_into_one_parent_stays_one_node(write_files: WriteFiles, isa: GroupNode) -> None:
    directory = write_files(EA | {"isa/more/ea/profile.yaml": "- MORE\n", "isa/more/ea/MORE/profile.yaml": "x: 1\n"})
    Profiles.load_into(Placement(directory / "isa", None, isa.owner), isa)
    Profiles.load_into(Placement(directory / "isa/more", None, isa.owner), isa)
    [profiles] = isa.children
    assert [child.name for child in profiles.children] == ["EA", "MORE"]
