import pytest
from pydantic import BaseModel, ConfigDict, ValidationError

from bedrock.isa.declaration.assembly_string import AssemblyString


class _Holder(BaseModel):
    model_config = ConfigDict(strict=True)

    code: AssemblyString


def test_keeps_the_text_as_assembly() -> None:
    code = _Holder.model_validate({"code": "LEA.Q [PC + symbol@pcrel32s], R0"}).code
    assert isinstance(code, AssemblyString)
    assert code == "LEA.Q [PC + symbol@pcrel32s], R0"


def test_rejects_a_number() -> None:
    with pytest.raises(ValidationError):
        _Holder.model_validate({"code": 0})
