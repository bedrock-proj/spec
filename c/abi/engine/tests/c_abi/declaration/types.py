import pytest
from pydantic import ValidationError

from bedrock.c_abi.declaration.types import CTypeDeclaration, CTypesDeclaration
from bedrock.declaration.main import load
from tests.specification import C_ABI


def test_c_types_read() -> None:
    types = {entry.name: entry for entry in load(CTypesDeclaration, C_ABI / "types.yaml").types}
    assert (types["int"].bytes, types["int"].align, types["int"].aliases) == (4, 4, ["wchar_t"])
    assert types["_Bool"].aliases == ()
    assert types["__int128"].return_class.members == ("GENERAL_PAIR",)
    assert types["max_align_t"].return_class.members == ("INDIRECT",)


def test_rejects_a_type_without_alignment() -> None:
    with pytest.raises(ValidationError):
        CTypeDeclaration.model_validate({"name": "int", "bytes": 4, "return_class": "c/abi/registers/return#GENERAL"})
