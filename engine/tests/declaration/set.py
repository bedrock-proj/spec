import pytest
from pydantic import ValidationError

from bedrock.declaration.range import InclusiveRangeDeclaration
from bedrock.declaration.reference import SpecificationReferenceDeclaration
from bedrock.declaration.set import ScalarSetDeclaration
from bedrock.declaration.tagged_reference import TaggedSpecificationReference


def test_one_scalar() -> None:
    assert ScalarSetDeclaration[int].model_validate(3) == ScalarSetDeclaration[int](values=frozenset((3,)))


def test_list_drops_duplicates() -> None:
    assert ScalarSetDeclaration[int].model_validate([1, 2, 2]).values == frozenset((1, 2))


def test_order_does_not_matter() -> None:
    assert ScalarSetDeclaration[int].model_validate([1, 2]) == ScalarSetDeclaration[int].model_validate([2, 1])


def test_one_range() -> None:
    assert ScalarSetDeclaration[int].model_validate({"start": 1, "end": 3}).ranges == frozenset(
        (InclusiveRangeDeclaration[int](start=1, end=3),)
    )


def test_scalars_and_ranges_split() -> None:
    members = ScalarSetDeclaration[int].model_validate([1, {"start": 2, "end": 5}])
    assert members.values == frozenset((1,))
    assert members.ranges == frozenset((InclusiveRangeDeclaration[int](start=2, end=5),))


def test_inner_list_is_a_set() -> None:
    members = ScalarSetDeclaration[int].model_validate([[1, [2]], 7])
    assert members.values == frozenset((7,))
    assert members.sets == frozenset(
        (
            ScalarSetDeclaration[int](
                values=frozenset((1,)), sets=frozenset((ScalarSetDeclaration[int](values=frozenset((2,))),))
            ),
        )
    )


def test_name_range() -> None:
    assert ScalarSetDeclaration[str].model_validate({"start": "R0", "end": "R15"}).ranges == frozenset(
        (InclusiveRangeDeclaration[str](start="R0", end="R15"),)
    )


def test_references_are_parsed() -> None:
    members = ScalarSetDeclaration[SpecificationReferenceDeclaration].model_validate(
        [
            TaggedSpecificationReference("isa/registers/GENERAL/R0"),
            TaggedSpecificationReference("isa/registers/GENERAL/R1"),
        ]
    )
    assert members.values == frozenset(
        (
            SpecificationReferenceDeclaration.model_validate(TaggedSpecificationReference("isa/registers/GENERAL/R0")),
            SpecificationReferenceDeclaration.model_validate(TaggedSpecificationReference("isa/registers/GENERAL/R1")),
        )
    )


@pytest.mark.parametrize("value", ["x", ["1", 2], True, [True], {"start": 1, "end": 2, "step": 1}, {"end": 2}])
def test_integer_set_rejects(value: object) -> None:
    with pytest.raises(ValidationError):
        ScalarSetDeclaration[int].model_validate(value)


DOMAIN = ["A", "B", "C", "D"]


@pytest.mark.parametrize(
    ("value", "chosen", "missing"),
    [
        (["C", "A"], ["A", "C"], []),
        ({"start": "B", "end": "C"}, ["B", "C"], []),
        ({"start": "C"}, ["C", "D"], []),
        ([["D"], "A"], ["A", "D"], []),
        (["A", "X"], ["A"], ["X"]),
        ({"start": "B", "end": "X"}, [], ["X"]),
        ({"start": "C", "end": "B"}, [], ["C"]),
    ],
)
def test_expand_gives_the_members_of_a_domain_in_its_order(
    value: object, chosen: list[str], missing: list[str]
) -> None:
    assert ScalarSetDeclaration[str].model_validate(value).expand(DOMAIN) == (chosen, missing)
