import pytest
from pydantic import ValidationError

from bedrock.cfi.declaration.control_register_fragment import ControlRegisterFragmentDeclaration
from bedrock.declaration.layout.main import GenericBitLayoutPatternDeclaration
from bedrock.declaration.main import load, validate
from tests.specification import ISA, read_mapping

UINFO = ISA / "extensions/CFI/control_registers/UINFO"


def test_uinfo_fragment_reads() -> None:
    fragment = load(ControlRegisterFragmentDeclaration, UINFO)
    assert fragment.augments.path == ("control_registers", "UINFO")
    assert fragment.references == (fragment.augments,)
    layout = fragment.layout
    assert isinstance(layout, GenericBitLayoutPatternDeclaration)
    (field,) = layout.fields
    assert (field.name, field.letter) == ("SAVED_LANDING_PENDING", "L")


def test_rejects_a_key_of_the_base_control_register() -> None:
    data = read_mapping(UINFO / "control_register.yaml")
    with pytest.raises(ValidationError):
        validate(ControlRegisterFragmentDeclaration, {**data, "selector": 1})
