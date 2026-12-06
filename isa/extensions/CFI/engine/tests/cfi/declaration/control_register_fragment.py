import pytest
from pydantic import ValidationError

from bedrock.cfi.declaration.control_register_fragment import ControlRegisterFragmentDeclaration
from bedrock.declaration.layout.main import GenericBitLayoutPatternDeclaration
from bedrock.declaration.main import load
from tests.specification import ISA

UINFO = ISA / "extensions/CFI/control_registers/UINFO/control_register.yaml"


def test_uinfo_fragment_reads() -> None:
    layout = load(ControlRegisterFragmentDeclaration, UINFO).layout
    assert isinstance(layout, GenericBitLayoutPatternDeclaration)
    (field,) = layout.fields
    assert (field.name, field.letter) == ("SAVED_LANDING_PENDING", "L")


def test_rejects_a_key_of_the_base_control_register() -> None:
    with pytest.raises(ValidationError):
        ControlRegisterFragmentDeclaration.model_validate(
            {"selector": 1, "layout": {"pattern": "L", "fields": [{"name": "A", "letter": "L", "description": "d"}]}}
        )
