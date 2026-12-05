import pathlib
from collections.abc import Callable, Sequence
from typing import Annotated

import pydantic
import pytest
from pydantic import BaseModel

from bedrock.declaration.content import CONTENT_CONFIG
from bedrock.declaration.document import read_document
from bedrock.declaration.member import MemberMixin
from bedrock.declaration.merge import MergeRule
from bedrock.declaration.tree.node import Node
from bedrock.declaration.tree.node.declaration import DeclarationNode
from bedrock.declaration.tree.node.declaration.source import Source
from bedrock.declaration.tree.node.group import GroupNode
from bedrock.declaration.unparsed import Unparsed

WriteFiles = Callable[[dict[str, str]], pathlib.Path]


class Order(MemberMixin):
    value: int


class OrderTable(BaseModel):
    model_config = CONTENT_CONFIG

    orders: list[Order]


class Orders(DeclarationNode[OrderTable]):
    file_name = "memory_order.yaml"


class Merged(DeclarationNode[Unparsed]):
    file_name = "memory_order.yaml"
    merges = True


ORDERS = "orders:\n  - name: RELAXED\n    value: 0\n  - name: ACQUIRE\n    value: 1\n"


def declare[C: BaseModel](node: DeclarationNode[C], *files: pathlib.Path) -> DeclarationNode[C]:
    node.sources.extend(Source(file, node.owner, read_document(file)) for file in files)
    return node


def test_content_is_parsed_and_its_named_parts_become_members(write_files: WriteFiles, isa: GroupNode) -> None:
    file = write_files({"isa/memory_order.yaml": ORDERS}) / "isa/memory_order.yaml"
    orders = Orders("memory_order", isa)
    declare(orders, file).parse_content()
    assert orders.content.orders[1].value == 1
    assert [str(child.compute_path()) for child in orders.children] == [
        "isa/memory_order#RELAXED",
        "isa/memory_order#ACQUIRE",
    ]


def test_content_with_an_unknown_key_is_rejected(write_files: WriteFiles, isa: GroupNode) -> None:
    file = write_files({"isa/memory_order.yaml": ORDERS + "default: RELAXED\n"}) / "isa/memory_order.yaml"
    with pytest.raises(ValueError):
        declare(Orders("memory_order", isa), file).parse_content()


def test_class_with_a_file_and_no_content_model_is_rejected_when_defined() -> None:
    with pytest.raises(TypeError, match="no content model"):

        class X(DeclarationNode):
            file_name = "x.yaml"


def test_subclass_inherits_the_content_model() -> None:
    class Y(Orders):
        pass

    assert Y.content_type is OrderTable


def test_unparsed_keeps_every_document_in_order(write_files: WriteFiles, isa: GroupNode) -> None:
    directory = write_files({"isa/memory_order.yaml": ORDERS, "isa/extensions/FP/memory_order.yaml": "x: 1\n"})
    kept = declare(
        Merged("memory_order", isa),
        directory / "isa/memory_order.yaml",
        directory / "isa/extensions/FP/memory_order.yaml",
    )
    kept.parse_content()
    assert kept.content.documents == tuple(source.document for source in kept.sources)
    assert len(kept.content.documents) == 2
    assert kept.children == ()


def test_two_sources_of_a_class_that_does_not_merge_are_rejected(write_files: WriteFiles, isa: GroupNode) -> None:
    directory = write_files({"isa/memory_order.yaml": ORDERS, "isa/extensions/FP/memory_order.yaml": ORDERS})
    orders = declare(
        Orders("memory_order", isa),
        directory / "isa/memory_order.yaml",
        directory / "isa/extensions/FP/memory_order.yaml",
    )
    with pytest.raises(ValueError, match="does not merge"):
        orders.parse_content()


class _Overlay(MergeRule):
    """Lays one bit pattern over another of the same length; `_` is a blank."""

    def merge(self, base: object, overlay: object) -> object:
        assert isinstance(base, str) and isinstance(overlay, str)
        return "".join(below if above == "_" else above for below, above in zip(base, overlay, strict=True))


class _Bits(MemberMixin):
    letter: str


class _Layout(BaseModel):
    model_config = CONTENT_CONFIG

    pattern: Annotated[str, _Overlay()]
    fields: list[_Bits]


class _LayoutSlot(MemberMixin):
    description: str
    layout: _Layout


class _RegisterSlot(MemberMixin):
    register_: str = pydantic.Field(alias="register")


class _Frame(BaseModel):
    model_config = CONTENT_CONFIG

    slots: list[_LayoutSlot | _RegisterSlot]


class _Uinfo(BaseModel):
    model_config = CONTENT_CONFIG

    description: str
    layout: _Layout


class _FrameNode(DeclarationNode[_Frame]):
    file_name = "frame.yaml"
    merges = True


class _UinfoNode(DeclarationNode[_Uinfo]):
    file_name = "uinfo.yaml"
    merges = True


class _Extension(DeclarationNode):
    owns_contents = True


def _slot(name: str, pattern: str, letter: str) -> dict[str, object]:
    return {
        "name": name,
        "description": "d",
        "layout": {"pattern": pattern, "fields": [{"name": name + "_F", "letter": letter}]},
    }


def _frame_sources(isa: GroupNode, overlay_slots: Sequence[object]) -> tuple[_FrameNode, Node]:
    cfi = _Extension("CFI", isa)
    frame = _FrameNode("FRAME", isa)
    base = {"slots": [_slot("FRAME_CONTROL", "SS__", "S"), {"name": "SAVED_PC", "register": "PC"}]}
    frame.sources.append(Source(pathlib.Path("frame.yaml"), frame.owner, base))
    frame.sources.append(Source(pathlib.Path("cfi.yaml"), cfi, {"slots": overlay_slots}))
    frame.parse_content()
    return frame, cfi


def _owner_of(frame: _FrameNode, path: str) -> Node:
    return next(node.owner for node in frame.walk() if str(node.compute_path()) == path)


def test_member_added_by_an_overlay_belongs_to_the_overlay_owner(isa: GroupNode) -> None:
    overlay = [
        {
            "name": "FRAME_CONTROL",
            "layout": {"pattern": "__L_", "fields": [{"name": "SAVED_LANDING_PENDING", "letter": "L"}]},
        }
    ]
    frame, cfi = _frame_sources(isa, overlay)
    assert _owner_of(frame, "isa/FRAME#FRAME_CONTROL.SAVED_LANDING_PENDING") is cfi
    assert _owner_of(frame, "isa/FRAME#FRAME_CONTROL") is frame.owner
    assert _owner_of(frame, "isa/FRAME#FRAME_CONTROL.FRAME_CONTROL_F") is frame.owner


def test_member_inside_an_added_member_inherits_its_owner(isa: GroupNode) -> None:
    frame, cfi = _frame_sources(isa, [_slot("SHADOW", "L___", "L")])
    assert _owner_of(frame, "isa/FRAME#SHADOW") is cfi
    assert _owner_of(frame, "isa/FRAME#SHADOW.SHADOW_F") is cfi


def test_merged_content_is_validated_once_as_a_whole(isa: GroupNode) -> None:
    uinfo = _UinfoNode("UINFO", isa)
    base = {"description": "base", "layout": {"pattern": "____EEEE", "fields": [{"name": "E", "letter": "E"}]}}
    overlay = {"layout": {"pattern": "_L______", "fields": [{"name": "L", "letter": "L"}]}}
    uinfo.sources.append(Source(pathlib.Path("uinfo.yaml"), uinfo.owner, base))
    uinfo.sources.append(Source(pathlib.Path("cfi.yaml"), _Extension("CFI", isa), overlay))
    uinfo.parse_content()
    assert uinfo.content.layout.pattern == "_L__EEEE"
    assert uinfo.content.description == "base"
