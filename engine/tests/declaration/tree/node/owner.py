import pathlib
from collections.abc import Callable

from bedrock.declaration.path import Path
from bedrock.declaration.tree.node import Node
from bedrock.declaration.tree.node.collection import CollectionNode
from bedrock.declaration.tree.node.declaration import DeclarationNode
from bedrock.declaration.tree.node.element_list import ElementListMixin
from bedrock.declaration.tree.node.group import GroupNode
from bedrock.declaration.tree.placement import Placement
from bedrock.declaration.tree.root import NodeRoot
from bedrock.declaration.unparsed import Unparsed

WriteFiles = Callable[[dict[str, str]], pathlib.Path]


class _Extension(DeclarationNode):
    owns_contents = True


class _Register(DeclarationNode[Unparsed]):
    file_name = "register.yaml"
    merges = True


class _RegisterGroup(ElementListMixin, DeclarationNode[Unparsed]):
    file_name = "group.yaml"
    merges = True
    list_file = "register.yaml"
    element = _Register


class _RegisterGroups(CollectionNode):
    directory_name = "registers"
    list_file = "register.yaml"
    element = _RegisterGroup
    addressed = True


def test_node_made_by_hand_belongs_to_its_parents_owner() -> None:
    root = NodeRoot()
    isa = GroupNode("isa", root)
    assert DeclarationNode("A", isa).owner is root


def test_owning_node_owns_itself(isa: GroupNode, addressed: type[CollectionNode]) -> None:
    extension = _Extension("FP", addressed("extensions", isa))
    assert extension.owner is extension


def test_extension_element_added_to_a_base_group_belongs_to_the_extension(
    write_files: WriteFiles, isa: GroupNode, addressed: type[CollectionNode]
) -> None:
    directory = write_files(
        {
            "isa/registers/register.yaml": "- STATE\n",
            "isa/registers/STATE/group.yaml": "title: state registers\n",
            "isa/registers/STATE/register.yaml": "- FLAGS\n",
            "isa/registers/STATE/FLAGS/register.yaml": "encoding: none\n",
            "isa/extensions/FP/registers/register.yaml": "- STATE\n",
            "isa/extensions/FP/registers/STATE/register.yaml": "- FFLAGS\n",
            "isa/extensions/FP/registers/STATE/FFLAGS/register.yaml": "encoding: none\n",
        }
    )
    _RegisterGroups.load_into(Placement(directory / "isa", None, isa.owner), isa)
    fp = _Extension("FP", addressed("extensions", isa))
    _RegisterGroups.load_into(Placement(directory / "isa/extensions/FP", isa, fp.owner), fp)
    state = isa.find_node(Path.parse("registers/STATE"))
    assert state.find_child("FFLAGS", inner=False).owner is fp
    assert state.owner is not fp


def test_walk_visits_every_node_from_the_top(sample_tree: tuple[NodeRoot, dict[str, Node]]) -> None:
    root, nodes = sample_tree
    visited = list(root.walk())
    assert visited[0] is root
    assert {str(node.compute_path()) for node in visited} >= set(nodes)


def test_root_adds_no_name_to_a_path() -> None:
    assert str(GroupNode("isa", NodeRoot()).compute_path()) == "isa"


class _LoadingExtension(_Extension):
    contents = (_RegisterGroups,)


def test_owning_node_is_the_owner_of_what_it_loads(
    write_files: WriteFiles, isa: GroupNode, addressed: type[CollectionNode]
) -> None:
    directory = write_files(
        {
            "registers/register.yaml": "- STATE\n",
            "registers/STATE/group.yaml": "title: state registers\n",
            "registers/STATE/register.yaml": "- FLAGS\n",
            "registers/STATE/FLAGS/register.yaml": "encoding: none\n",
        }
    )
    fp = _LoadingExtension("FP", addressed("extensions", isa))
    fp.load_contents(Placement(directory, None, isa.owner))
    assert {node.owner for node in fp.walk() if node is not fp} == {fp}
    assert len(list(fp.walk())) == 4


class _ListingExtension(ElementListMixin, DeclarationNode[Unparsed]):
    file_name = "extension.yaml"
    owns_contents = True
    list_file = "register.yaml"
    element = _Register


def test_owning_node_with_a_list_is_the_owner_of_its_elements(write_files: WriteFiles, isa: GroupNode) -> None:
    directory = write_files({"register.yaml": "- FLAGS\n", "FLAGS/register.yaml": "encoding: none\n"})
    fp = _ListingExtension("FP", isa)
    fp.load_contents(Placement(directory, None, isa.owner))
    flags = fp.find_child("FLAGS", inner=False)
    assert isinstance(flags, _Register)
    assert (flags.owner, flags.sources[0].owner) == (fp, fp)


def test_node_given_an_owner_keeps_it() -> None:
    root = NodeRoot()
    isa = GroupNode("isa", root)
    other = GroupNode("other", root)
    assert DeclarationNode("A", isa, owner=other).owner is other
