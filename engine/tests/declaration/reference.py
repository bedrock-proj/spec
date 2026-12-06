import pathlib
from typing import cast

import pytest
from pydantic import BaseModel

from bedrock.declaration.content import CONTENT_CONFIG
from bedrock.declaration.error import NotFound, ReferenceKindError
from bedrock.declaration.member import MemberMixin
from bedrock.declaration.reference import Reference
from bedrock.declaration.tree.node import Node
from bedrock.declaration.tree.node.declaration import DeclarationNode
from bedrock.declaration.tree.node.declaration.source import Source
from bedrock.declaration.tree.node.group import GroupNode
from bedrock.declaration.tree.node.member import MemberNode
from bedrock.declaration.tree.root import NodeRoot

SampleTree = tuple[NodeRoot, dict[str, Node]]

R0 = "isa/registers/GENERAL/R0"
PABITS = "isa/cpuid/classes/IMPLEMENTATION/ADDRESS_WIDTHS/PARAMETERS#PABITS"


def pabits_content(nodes: dict[str, Node]) -> MemberMixin:
    """The content of the `PABITS` member node in the sample tree."""
    return cast(MemberNode[MemberMixin], nodes[PABITS]).content


class ToDeclaration(BaseModel):
    model_config = CONTENT_CONFIG

    target: Reference[DeclarationNode]


class ToMember(BaseModel):
    model_config = CONTENT_CONFIG

    target: Reference[MemberMixin]


class ToGroupOrDeclaration(BaseModel):
    model_config = CONTENT_CONFIG

    target: Reference[GroupNode | DeclarationNode]


class ToAnyNode(BaseModel):
    model_config = CONTENT_CONFIG

    target: Reference[Node]


class ToGroup(BaseModel):
    model_config = CONTENT_CONFIG

    target: Reference[GroupNode]


def test_reference_resolves_to_a_node_of_its_kind(sample_tree: SampleTree) -> None:
    root, nodes = sample_tree
    reference = ToDeclaration.model_validate({"target": R0}).target
    reference.resolve(root)
    assert reference.target is nodes[R0]


def test_reference_to_a_member_gives_the_member_content(sample_tree: SampleTree) -> None:
    root, nodes = sample_tree
    reference = ToMember.model_validate({"target": PABITS}).target
    reference.resolve(root)
    assert reference.target is pabits_content(nodes)


def test_reference_with_two_kinds_accepts_either(sample_tree: SampleTree) -> None:
    root, nodes = sample_tree
    for path in ("isa", R0):
        reference = ToGroupOrDeclaration.model_validate({"target": path}).target
        reference.resolve(root)
        assert reference.target is nodes[path]


def test_reference_kind_follows_inheritance(sample_tree: SampleTree) -> None:
    root, nodes = sample_tree
    reference = ToAnyNode.model_validate({"target": R0}).target
    reference.resolve(root)
    assert reference.target is nodes[R0]


def test_reference_to_a_node_of_another_kind_is_rejected(sample_tree: SampleTree) -> None:
    root, _ = sample_tree
    reference = ToGroup.model_validate({"target": R0}).target
    with pytest.raises(ReferenceKindError, match=f"^the reference to {R0}: .*DeclarationNode.*GroupNode"):
        reference.resolve(root)


def test_reference_to_a_missing_path_is_rejected(sample_tree: SampleTree) -> None:
    root, _ = sample_tree
    reference = ToDeclaration.model_validate({"target": "isa/registers/GENERAL/R99"}).target
    with pytest.raises(NotFound, match="^the reference to isa/registers/GENERAL/R99: .*'R99'"):
        reference.resolve(root)


def test_target_before_resolution_is_rejected() -> None:
    reference = ToDeclaration.model_validate({"target": R0}).target
    with pytest.raises(RuntimeError):
        _ = reference.target


def test_second_resolution_is_rejected(sample_tree: SampleTree) -> None:
    root, _ = sample_tree
    reference = ToDeclaration.model_validate({"target": R0}).target
    reference.resolve(root)
    with pytest.raises(RuntimeError):
        reference.resolve(root)


def test_reference_kind_that_is_neither_a_node_nor_a_member_is_rejected() -> None:
    with pytest.raises(TypeError, match="int"):

        class M(BaseModel):
            r: Reference[int]


def test_reference_holds_the_path_and_its_kinds() -> None:
    reference = ToGroupOrDeclaration.model_validate({"target": PABITS}).target
    assert str(reference.path) == PABITS
    assert reference.kinds == (GroupNode, DeclarationNode)


class Operand(BaseModel):
    model_config = CONTENT_CONFIG

    source: Reference[DeclarationNode]


class Instruction(BaseModel):
    model_config = CONTENT_CONFIG

    operands: list[Operand]
    width: Reference[MemberMixin]


class InstructionNode(DeclarationNode[Instruction]):
    file_name = "instruction.yaml"


def test_declaration_resolves_every_reference_in_its_content(sample_tree: SampleTree) -> None:
    root, nodes = sample_tree
    fflags = "isa/registers/STATE/FFLAGS"
    instruction = InstructionNode("HALT", nodes["isa"])
    document = {"operands": [{"source": R0}, {"source": fflags}], "width": PABITS}
    instruction.sources.append(Source(pathlib.Path("instruction.yaml"), root, document))
    instruction.parse_content()
    instruction.resolve_references(root)
    content = instruction.content
    assert [operand.source.target for operand in content.operands] == [nodes[R0], nodes[fflags]]
    assert content.width.target is pabits_content(nodes)


class OtherMember(MemberMixin):
    pass


class ToDeclarationOrMember(BaseModel):
    model_config = CONTENT_CONFIG

    target: Reference[DeclarationNode | MemberMixin]


class ToDeclarationOrOtherMember(BaseModel):
    model_config = CONTENT_CONFIG

    target: Reference[GroupNode | OtherMember]


def test_reference_to_a_node_or_a_member_resolves_either(sample_tree: SampleTree) -> None:
    root, nodes = sample_tree
    to_node = ToDeclarationOrMember.model_validate({"target": R0}).target
    to_member = ToDeclarationOrMember.model_validate({"target": PABITS}).target
    to_node.resolve(root)
    to_member.resolve(root)
    assert (to_node.target, to_member.target) == (nodes[R0], pabits_content(nodes))


def test_member_of_a_kind_not_listed_is_rejected_by_its_content_class(sample_tree: SampleTree) -> None:
    root, _ = sample_tree
    reference = ToDeclarationOrOtherMember.model_validate({"target": PABITS}).target
    message = f"^the reference to {PABITS}: it names a MemberMixin, not a GroupNode or OtherMember$"
    with pytest.raises(ReferenceKindError, match=message):
        reference.resolve(root)
