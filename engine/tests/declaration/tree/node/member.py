from pydantic import BaseModel

from bedrock.declaration.content import CONTENT_CONFIG
from bedrock.declaration.member import MemberMixin
from bedrock.declaration.tree.node.declaration import DeclarationNode
from bedrock.declaration.tree.node.group import GroupNode
from bedrock.declaration.tree.node.member import MemberNode


class Value(MemberMixin):
    value: int


class Field(MemberMixin):
    letter: str
    values: list[Value] = []


class Layout(BaseModel):
    model_config = CONTENT_CONFIG

    pattern: str
    fields: list[Field]


class RegisterSlot(BaseModel):
    model_config = CONTENT_CONFIG

    registers: str


class PackedSlot(MemberMixin):
    layout: Layout


class Record(BaseModel):
    model_config = CONTENT_CONFIG

    slots: list[RegisterSlot | PackedSlot]


def paths_under(node: DeclarationNode | MemberNode[MemberMixin]) -> list[str]:
    found = []
    for child in node.children:
        found.append(str(child.compute_path()))
        assert isinstance(child, MemberNode)
        found.extend(paths_under(child))
    return found


def test_named_parts_become_members_through_unnamed_models(isa: GroupNode) -> None:
    ptcr = DeclarationNode("PTCR", isa)
    content = Layout(
        pattern="TTP",
        fields=[Field(name="TT", letter="T", values=[Value(name="LA45", value=2)]), Field(name="PE", letter="P")],
    )
    MemberNode.add_members(ptcr, content)
    assert paths_under(ptcr) == ["isa/PTCR#TT", "isa/PTCR#TT.LA45", "isa/PTCR#PE"]


def test_only_named_elements_of_a_mixed_list_become_members(isa: GroupNode) -> None:
    user = DeclarationNode("USER", isa)
    presence = PackedSlot(name="PRESENCE", layout=Layout(pattern="F", fields=[Field(name="F", letter="F")]))
    MemberNode.add_members(user, Record(slots=[RegisterSlot(registers="isa/registers/STATE/FFLAGS"), presence]))
    assert paths_under(user) == ["isa/USER#PRESENCE", "isa/USER#PRESENCE.F"]


def test_member_keeps_its_content(isa: GroupNode) -> None:
    order = Value(name="ACQUIRE", value=1)
    member = MemberNode(order, DeclarationNode("memory_order", isa))
    assert (member.name, member.content) == ("ACQUIRE", order)


def test_member_belongs_to_the_owner_its_name_chain_maps_to_and_its_members_inherit_it(isa: GroupNode) -> None:
    extension = DeclarationNode("EXT", isa)
    record = DeclarationNode("REC", isa)
    content = Layout(pattern="TP", fields=[Field(name="TT", letter="T", values=[Value(name="A", value=1)])])
    MemberNode.add_members(record, content, {("TT",): extension})
    owners = {str(node.compute_path()): node.owner for node in record.walk()}
    assert owners["isa/REC#TT"] is extension
    assert owners["isa/REC#TT.A"] is extension


class Lookup(BaseModel):
    model_config = CONTENT_CONFIG

    by_key: dict[str, Value]


def test_named_value_of_a_mapping_becomes_a_member(isa: GroupNode) -> None:
    table = DeclarationNode("TABLE", isa)
    MemberNode.add_members(table, Lookup(by_key={"low": Value(name="LOW", value=0)}))
    assert paths_under(table) == ["isa/TABLE#LOW"]
