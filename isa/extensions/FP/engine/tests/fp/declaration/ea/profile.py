import pytest
from pydantic import ValidationError

from bedrock.declaration.load_error import DeclarationLoadError
from bedrock.declaration.main import load
from bedrock.fp.declaration.ea.profile import EaProfileDeclaration
from bedrock.isa.declaration.ea.profile import EaProfileDeclaration as BaseEaProfileDeclaration
from tests.specification import ISA

FEA = ISA / "extensions/FP/ea/FEA"


def test_reads_the_fp_profile() -> None:
    profile = load(EaProfileDeclaration, FEA)
    assert profile.forms.items["IMM"].kind == "float_immediate"


def test_the_base_profile_type_rejects_the_fp_form_kind() -> None:
    with pytest.raises(DeclarationLoadError) as caught:
        load(BaseEaProfileDeclaration, FEA)
    (error,) = caught.value.exceptions
    assert isinstance(error, ValidationError)
    assert error.__notes__ == [str(FEA / "IMM/form.yaml")]
    assert error.errors()[0]["loc"] == ("kind",)
