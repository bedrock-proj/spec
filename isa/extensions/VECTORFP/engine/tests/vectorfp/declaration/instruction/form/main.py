from typing import cast

import pytest

from bedrock.vectorfp.declaration.instruction.form.main import InstructionFormDeclaration
from tests.specification import ISA, read_mapping


def _forms(path: str) -> list[InstructionFormDeclaration]:
    forms = read_mapping(ISA / path / "instruction.yaml")["forms"]
    assert isinstance(forms, list)
    return [InstructionFormDeclaration.model_validate(form) for form in cast(list[object], forms)]


# No VECTORFP instruction carries these words yet, so the forms of the modules that own them stand in.
@pytest.mark.parametrize(
    ("path", "kind"),
    [
        ("extensions/VECTOR/instructions/VGATHER", "address"),
        ("extensions/VECTOR/instructions/VGATHER", "displacement"),
        ("extensions/FP/instructions/FMOVCR", "float_constant"),
    ],
    ids=["vector_fixed", "vector_payload", "fp_payload"],
)
def test_takes_the_words_of_both_modules(path: str, kind: str) -> None:
    forms = _forms(path)
    assert any(fixed.kind == kind for form in forms for fixed in form.fixed) or any(
        payload.kind == kind for form in forms for payload in form.payload
    )


def test_takes_the_fp_constant_values() -> None:
    (payload,) = _forms("extensions/FP/instructions/FMOVCR")[0].payload
    assert payload.values and payload.values[0].name
