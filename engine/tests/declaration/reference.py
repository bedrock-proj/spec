import pytest
from pydantic import ValidationError

from bedrock.declaration.reference import SpecificationReferenceDeclaration
from bedrock.declaration.tagged_reference import TaggedSpecificationReference


def test_path_without_members() -> None:
    reference = SpecificationReferenceDeclaration.model_validate(
        TaggedSpecificationReference("isa/registers/formats/FLAGS")
    )
    assert (reference.spec, reference.path, reference.members) == (
        "isa",
        ("registers", "formats", "FLAGS"),
        (),
    )


def test_members_after_hash() -> None:
    reference = SpecificationReferenceDeclaration.model_validate(
        TaggedSpecificationReference(
            "elf/properties#GNU_PROPERTY_BEDROCK_FEATURE_1_AND.GNU_PROPERTY_BEDROCK_FEATURE_1_CFI"
        )
    )
    assert reference.path == ("properties",)
    assert reference.members == ("GNU_PROPERTY_BEDROCK_FEATURE_1_AND", "GNU_PROPERTY_BEDROCK_FEATURE_1_CFI")


def test_c_abi_spec_takes_two_segments() -> None:
    reference = SpecificationReferenceDeclaration.model_validate(TaggedSpecificationReference("c/abi/types"))
    assert (reference.spec, reference.path) == ("c/abi", ("types",))


def test_spec_root_has_an_empty_path() -> None:
    assert SpecificationReferenceDeclaration.model_validate(TaggedSpecificationReference("isa")).path == ()


@pytest.mark.parametrize(
    "text", ["registers/GENERAL", "isa/", "isa/registers#", "isa//registers", "isa/registers#A..B"]
)
def test_rejects_a_string_that_is_not_a_reference(text: str) -> None:
    with pytest.raises(ValidationError):
        SpecificationReferenceDeclaration.model_validate(TaggedSpecificationReference(text))


def test_rejects_a_reference_written_as_plain_text() -> None:
    with pytest.raises(ValidationError, match=r"a reference is written `!ref <path>`, not as plain text: 'isa/size#Q'"):
        SpecificationReferenceDeclaration.model_validate("isa/size#Q")


@pytest.mark.parametrize(
    "text", ["isa/registers/GENERAL/R0", "isa/size#SIZE_BWLQ", "c/abi/registers/return#CLASS", "elf"]
)
def test_text_is_the_reference_as_written(text: str) -> None:
    assert SpecificationReferenceDeclaration.model_validate(TaggedSpecificationReference(text)).text == text
