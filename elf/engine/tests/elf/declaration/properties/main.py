import pytest
from pydantic import ValidationError

from bedrock.declaration.main import load
from bedrock.elf.declaration.properties.bits.extension import ProgramPropertyExtensionBitDeclaration
from bedrock.elf.declaration.properties.bits.feature import ProgramPropertyFeatureBitDeclaration
from bedrock.elf.declaration.properties.bits.main import ProgramPropertyBitsDeclaration
from bedrock.elf.declaration.properties.bits_of import ProgramPropertyBitsOfDeclaration
from bedrock.elf.declaration.properties.main import ProgramPropertiesDeclaration
from bedrock.elf.declaration.properties.values import ProgramPropertyValuesDeclaration
from tests.specification import ELF


def test_properties_read_by_shape() -> None:
    properties = load(ProgramPropertiesDeclaration, ELF / "properties.yaml").properties
    feature, needed, used, continuation = properties
    assert isinstance(feature, ProgramPropertyBitsDeclaration)
    assert isinstance(feature.bits[0], ProgramPropertyFeatureBitDeclaration)
    assert isinstance(needed, ProgramPropertyBitsDeclaration)
    assert all(isinstance(bit, ProgramPropertyExtensionBitDeclaration) for bit in needed.bits)
    assert isinstance(used, ProgramPropertyBitsOfDeclaration) and used.bits_of == needed.name
    assert isinstance(continuation, ProgramPropertyValuesDeclaration) and len(continuation.values) == 2


def test_rejects_a_merge_that_does_not_fit_the_shape() -> None:
    with pytest.raises(ValidationError):
        ProgramPropertiesDeclaration.model_validate(
            {
                "data": "isa/size#L",
                "properties": [{"name": "P", "type": 0, "merge": "equal", "description": "d", "bits_of": "Q"}],
            }
        )
