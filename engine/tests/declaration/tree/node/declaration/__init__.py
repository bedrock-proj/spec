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

WriteFiles = Callable[[dict[str, str]], pathlib.Path]


class Order(MemberMixin):
    value: int


class OrderTable(BaseModel):
    model_config = CONTENT_CONFIG

    orders: list[Order]


class Orders(DeclarationNode[OrderTable]):
    file_name = "memory_order.yaml"


class Undescribed(DeclarationNode):
    file_name = "undescribed.yaml"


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


def test_declaration_with_files_from_extensions_is_rejected_until_merging_is_set(
    write_files: WriteFiles, isa: GroupNode
) -> None:
    directory = write_files({"isa/memory_order.yaml": ORDERS, "isa/extensions/FP/memory_order.yaml": ORDERS})
    orders = declare(
        Orders("memory_order", isa),
        directory / "isa/memory_order.yaml",
        directory / "isa/extensions/FP/memory_order.yaml",
    )
    with pytest.raises(ValueError, match="merge its files is not set"):
        orders.parse_content()


def test_class_without_a_content_model_cannot_parse(write_files: WriteFiles, isa: GroupNode) -> None:
    file = write_files({"isa/undescribed.yaml": "x: 1\n"}) / "isa/undescribed.yaml"
    with pytest.raises(TypeError, match="no content model"):
        declare(Undescribed("undescribed", isa), file).parse_content()
