import pathlib
from collections.abc import Callable

import pytest
from pydantic import BaseModel

from bedrock.declaration.content import CONTENT_CONFIG
from bedrock.declaration.document import read_document
from bedrock.declaration.member import MemberMixin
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
