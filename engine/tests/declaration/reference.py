import pytest
from pydantic import ValidationError

from bedrock.declaration.reference import SpecificationReferenceDeclaration


def test_path_without_members() -> None:
    reference = SpecificationReferenceDeclaration.model_validate("isa/registers/formats/FLAGS")
    assert (reference.spec, reference.path, reference.members) == ("isa", ("registers", "formats", "FLAGS"), ())


def test_members_after_hash() -> None:
    reference = SpecificationReferenceDeclaration.model_validate(
        "elf/properties#GNU_PROPERTY_BEDROCK_FEATURE_1_AND.GNU_PROPERTY_BEDROCK_FEATURE_1_CFI"
    )
    assert reference.path == ("properties",)
    assert reference.members == ("GNU_PROPERTY_BEDROCK_FEATURE_1_AND", "GNU_PROPERTY_BEDROCK_FEATURE_1_CFI")


def test_c_abi_spec_takes_two_segments() -> None:
    reference = SpecificationReferenceDeclaration.model_validate("c/abi/types")
    assert (reference.spec, reference.path) == ("c/abi", ("types",))


def test_spec_root_has_an_empty_path() -> None:
    assert SpecificationReferenceDeclaration.model_validate("isa").path == ()


@pytest.mark.parametrize(
    "text", ["registers/GENERAL", "isa/", "isa/registers#", "isa//registers", "isa/registers#A..B"]
)
def test_rejects_a_string_that_is_not_a_reference(text: str) -> None:
    with pytest.raises(ValidationError):
        SpecificationReferenceDeclaration.model_validate(text)
