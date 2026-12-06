import pytest
from pydantic import ValidationError

from bedrock.declaration.main import load
from bedrock.isa.declaration.memory_order import MemoryOrderDeclaration
from tests.specification import ISA


def test_memory_orders_read() -> None:
    orders = load(MemoryOrderDeclaration, ISA / "memory_order.yaml").orders
    assert [order.name for order in orders] == ["RELAXED", "ACQUIRE", "RELEASE", "ACQREL", "SEQCST"]


def test_rejects_an_alias() -> None:
    with pytest.raises(ValidationError):
        MemoryOrderDeclaration.model_validate(
            {"orders": [{"name": "RELAXED", "value": 0, "description": "d", "aliases": ["R"]}]}
        )
