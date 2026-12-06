import pytest
from pydantic import ValidationError

from bedrock.cfi.declaration.landing import ControlTransferLandingDeclaration
from bedrock.declaration.main import load
from tests.specification import ISA

CFI = ISA / "extensions/CFI"


def test_landing_instructions_read() -> None:
    instructions = load(ControlTransferLandingDeclaration, CFI / "landing.yaml").instructions
    assert [(reference.spec, reference.path) for reference in instructions] == [
        ("isa", ("instructions", "BKPT")),
        ("isa", ("extensions", "CFI", "instructions", "CFILAND")),
    ]


def test_rejects_a_single_reference() -> None:
    with pytest.raises(ValidationError):
        ControlTransferLandingDeclaration.model_validate({"instructions": "isa/instructions/BKPT"})
