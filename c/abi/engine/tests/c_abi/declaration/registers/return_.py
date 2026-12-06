import pytest
from pydantic import ValidationError

from bedrock.c_abi.declaration.registers.return_ import RegisterReturnClassDeclaration, RegisterReturnDeclaration
from bedrock.declaration.main import load
from bedrock.declaration.reference_set.member_set import SpecificationMemberSetDeclaration
from tests.specification import C_ABI


def test_return_classes_read() -> None:
    returns = load(RegisterReturnDeclaration, C_ABI / "registers/return.yaml")
    assert returns.sret_address.path == ("registers", "GENERAL", "R0")
    assert list(returns.classes) == [
        "GENERAL",
        "GENERAL_PAIR",
        "FLOAT",
        "FLOAT_PAIR",
        "VECTOR",
        "PREDICATE",
        "INDIRECT",
    ]
    indirect = returns.classes["INDIRECT"]
    assert isinstance(indirect.registers, SpecificationMemberSetDeclaration) and indirect.max_bytes == 16
    assert returns.classes["GENERAL"].max_bytes is None


def test_rejects_a_class_without_registers() -> None:
    with pytest.raises(ValidationError):
        RegisterReturnClassDeclaration.model_validate({"max_bytes": 16})
