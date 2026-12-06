import pytest
from pydantic import TypeAdapter, ValidationError

from bedrock.declaration.range import InclusiveRangeDeclaration
from bedrock.declaration.reference import SpecificationReferenceDeclaration
from bedrock.declaration.reference_set.main import SpecificationReferenceSetDeclaration
from bedrock.declaration.reference_set.member_set import SpecificationMemberSetDeclaration
from bedrock.declaration.tagged_reference import TaggedSpecificationReference

REFERENCE_SET = TypeAdapter[SpecificationReferenceSetDeclaration](SpecificationReferenceSetDeclaration)
GENERAL = TaggedSpecificationReference("isa/registers/GENERAL")


def test_one_reference() -> None:
    value = REFERENCE_SET.validate_python(TaggedSpecificationReference("isa/registers/STATE/FLAGS"))
    assert value == SpecificationReferenceDeclaration.model_validate(
        TaggedSpecificationReference("isa/registers/STATE/FLAGS")
    )


def test_member_range() -> None:
    value = REFERENCE_SET.validate_python({"collection": GENERAL, "range": {"start": "R0", "end": "R15"}})
    assert isinstance(value, SpecificationMemberSetDeclaration)
    assert value.collection.path == ("registers", "GENERAL")
    assert value.members.ranges == frozenset((InclusiveRangeDeclaration[str](start="R0", end="R15"),))


def test_member_list() -> None:
    value = REFERENCE_SET.validate_python({"collection": GENERAL, "list": ["R0", "R1"]})
    assert isinstance(value, SpecificationMemberSetDeclaration)
    assert value.members.values == frozenset(("R0", "R1"))


@pytest.mark.parametrize(
    "value",
    [
        {"collection": GENERAL},
        {"collection": GENERAL, "range": {"start": "R0", "end": "R1"}, "list": ["R0"]},
        {"collection": GENERAL, "range": ["R0"]},
        {"collection": GENERAL, "list": {"start": "R0"}},
        {"collection": "registers", "list": ["R0"]},
        {"collection": GENERAL, "list": ["R0"], "order": 1},
        3,
    ],
    ids=["no_members", "range_and_list", "range_as_list", "list_as_range", "bad_collection", "unknown_key", "number"],
)
def test_rejects(value: object) -> None:
    with pytest.raises(ValidationError):
        REFERENCE_SET.validate_python(value)
