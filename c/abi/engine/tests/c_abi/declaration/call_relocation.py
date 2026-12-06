import pytest
from pydantic import ValidationError

from bedrock.c_abi.declaration.call_relocation import CallRelocationDeclaration
from bedrock.declaration.main import load
from tests.specification import C_ABI


def test_call_relocations_read() -> None:
    call = load(CallRelocationDeclaration, C_ABI / "call_relocation.yaml")
    assert call.instruction.path == ("instructions", "CALL")
    assert call.forms.plt_address.path == ("relocations", "R_BEDROCK_PLT64")


def test_rejects_a_missing_form() -> None:
    with pytest.raises(ValidationError):
        CallRelocationDeclaration.model_validate(
            {"instruction": "isa/instructions/CALL", "forms": {"direct": "elf/relocations/R_BEDROCK_CALL32S"}}
        )
