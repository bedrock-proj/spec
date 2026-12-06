from typing import cast

import pytest

from bedrock.fp.declaration.instruction.form.payload.float_constant import (
    InstructionFormFloatConstantPayloadOperandDeclaration,
)
from bedrock.vector.declaration.instruction.form.fixed.address import InstructionFormAddressFixedOperandDeclaration
from bedrock.vector.declaration.instruction.form.payload.displacement import (
    InstructionFormDisplacementPayloadOperandDeclaration,
)
from bedrock.vectorfp.declaration.instruction.form.main import InstructionFormDeclaration
from tests.specification import ISA, read_mapping


def _forms(path: str) -> list[InstructionFormDeclaration]:
    forms = read_mapping(ISA / path / "instruction.yaml")["forms"]
    assert isinstance(forms, list)
    return [InstructionFormDeclaration.model_validate(form) for form in cast(list[object], forms)]


# No VECTORFP instruction carries these kinds yet, so the forms of the modules that own them stand in.
@pytest.mark.parametrize(
    ("path", "kind"),
    [
        ("extensions/VECTOR/instructions/VGATHER", InstructionFormAddressFixedOperandDeclaration),
        ("extensions/VECTOR/instructions/VGATHER", InstructionFormDisplacementPayloadOperandDeclaration),
        ("extensions/FP/instructions/FMOVCR", InstructionFormFloatConstantPayloadOperandDeclaration),
    ],
    ids=["vector_fixed", "vector_payload", "fp_payload"],
)
def test_takes_the_kinds_of_both_modules(path: str, kind: type[object]) -> None:
    assert any(isinstance(operand, kind) for form in _forms(path) for operand in (*form.fixed, *form.payload))
