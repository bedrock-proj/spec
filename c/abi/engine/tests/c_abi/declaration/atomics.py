import pytest
from pydantic import ValidationError

from bedrock.c_abi.declaration.atomics import AtomicLoweringDeclaration, AtomicsDeclaration
from bedrock.declaration.main import load
from tests.specification import C_ABI


def test_atomics_read() -> None:
    atomics = load(AtomicsDeclaration, C_ABI / "atomics.yaml")
    primitives = {primitive.name: primitive for primitive in atomics.primitives}
    exchange = primitives["atomic_compare_exchange"]
    assert (exchange.lowering.pattern, exchange.alternatives) == (None, ())
    assert primitives["atomic_load"].alternatives[0].instruction.path == ("instructions", "MOVACQ")
    assert [rmw.name for rmw in atomics.rmw][0] == "atomic_fetch_add"


def test_rejects_an_unknown_pattern() -> None:
    with pytest.raises(ValidationError):
        AtomicLoweringDeclaration.model_validate({"pattern": "ll_sc", "instruction": "isa/instructions/CMPXCHG"})
