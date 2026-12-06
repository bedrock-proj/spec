import pytest
from pydantic import ValidationError

from bedrock.c_abi.declaration.memory_order import CMemoryOrderLoweringDeclaration, CMemoryOrdersDeclaration
from bedrock.declaration.main import load
from bedrock.declaration.reference import SpecificationReferenceDeclaration
from tests.specification import C_ABI


def test_memory_orders_read() -> None:
    orders = load(CMemoryOrdersDeclaration, C_ABI / "memory_order.yaml").orders
    assert list(orders) == ["relaxed", "consume", "acquire", "release", "acq_rel", "seq_cst"]
    assert orders["relaxed"].load == ["access"] and orders["relaxed"].fence == []
    assert orders["acq_rel"].store == "unavailable"
    seq_cst_load = orders["seq_cst"].load
    assert seq_cst_load != "unavailable"
    assert isinstance(seq_cst_load[0], SpecificationReferenceDeclaration) and seq_cst_load[1] == "access"


@pytest.mark.parametrize("load", [None, "access", ["store"]], ids=["null", "bare word", "unknown word"])
def test_rejects_a_load(load: object) -> None:
    with pytest.raises(ValidationError):
        CMemoryOrderLoweringDeclaration.model_validate(
            {"instruction_order": "isa/memory_order#RELAXED", "load": load, "store": [], "fence": []}
        )
