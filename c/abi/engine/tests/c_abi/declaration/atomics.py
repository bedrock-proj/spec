import pytest
from pydantic import ValidationError

from bedrock.c_abi.declaration.atomics import AtomicsDeclaration
from bedrock.declaration.main import load
from tests.specification import C_ABI


def test_atomics_read() -> None:
    atomics = load(AtomicsDeclaration, C_ABI / "atomics.yaml")
    primitives = {primitive.name: primitive for primitive in atomics.primitives}
    exchange = primitives["atomic_compare_exchange"]
    assert (exchange.lowering.pattern, exchange.alternatives) == (None, ())
    assert primitives["atomic_load"].alternatives[0].instruction.path == ("instructions", "MOVACQ")
    assert [rmw.name for rmw in atomics.rmw][0] == "atomic_fetch_add"


def _primitive(**keys: object) -> dict[str, object]:
    lowering = {"instruction": "isa/instructions/CMPXCHG"}
    return {"primitives": [{"name": "p", "description": "d", "lowering": lowering, **keys}], "rmw": []}


@pytest.mark.parametrize(
    "keys",
    [
        {"lowering": {"pattern": "ll_sc", "instruction": "isa/instructions/CMPXCHG"}},
        {"alternatives": [{"pattern": "cas_loop", "instruction": "isa/instructions/CMPXCHG"}]},
    ],
    ids=["lowering", "alternative"],
)
def test_rejects_a_pattern_the_place_does_not_take(keys: dict[str, object]) -> None:
    with pytest.raises(ValidationError):
        AtomicsDeclaration.model_validate(_primitive(**keys))
