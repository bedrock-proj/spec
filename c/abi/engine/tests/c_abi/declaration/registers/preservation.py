import pytest
from pydantic import ValidationError

from bedrock.c_abi.declaration.registers.preservation import RegisterPreservationDeclaration
from bedrock.declaration.main import load
from bedrock.declaration.reference_set.member_set import SpecificationMemberSetDeclaration
from tests.specification import C_ABI


def test_preservation_reads() -> None:
    preservation = load(RegisterPreservationDeclaration, C_ABI / "registers/preservation.yaml")
    assert len(preservation.preserved) == 6 and len(preservation.volatile) == 6
    state = preservation.preserved[4]
    assert isinstance(state, SpecificationMemberSetDeclaration) and state.members.values == frozenset(
        ("FSTATUS", "VSTATUS")
    )


def test_rejects_a_missing_volatile_list() -> None:
    with pytest.raises(ValidationError):
        RegisterPreservationDeclaration.model_validate({"preserved": []})
