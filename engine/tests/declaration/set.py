import pytest

from bedrock.declaration.set import Set

FOUR_BITS = range(16)
FP_SLOTS = ["FFLAGS", *(f"F{n}" for n in range(16))]


def test_one_value_is_a_set_of_that_value() -> None:
    assert Set[int].model_validate(1).runs(FOUR_BITS) == (range(1, 2),)


def test_range_covers_both_ends() -> None:
    assert Set[int].model_validate({"start": 3, "end": 5}).runs(FOUR_BITS) == (range(3, 6),)


def test_list_mixes_values_and_ranges() -> None:
    assert Set[int].model_validate([0, {"start": 2, "end": 15}]).runs(FOUR_BITS) == (range(0, 1), range(2, 16))


def test_range_without_end_reaches_the_end_of_the_domain() -> None:
    assert Set[int].model_validate({"start": 1}).runs(FOUR_BITS) == (range(1, 16),)


def test_runs_follow_domain_order_not_written_order() -> None:
    assert Set[int].model_validate([{"start": 4, "end": 5}, 1]).runs(FOUR_BITS) == (range(1, 2), range(4, 6))


def test_adjacent_items_form_one_run() -> None:
    assert Set[int].model_validate([0, 1, {"start": 2, "end": 3}]).runs(FOUR_BITS) == (range(0, 4),)


def test_identifier_range_follows_the_collection_order() -> None:
    slots = Set[str].model_validate(["FFLAGS", {"start": "F0", "end": "F15"}])
    assert slots.runs(FP_SLOTS) == (FP_SLOTS,)


def test_overlapping_items_are_rejected() -> None:
    with pytest.raises(ValueError, match="appears twice"):
        Set[int].model_validate([0, {"start": 0, "end": 3}]).runs(FOUR_BITS)


def test_value_outside_the_domain_is_rejected() -> None:
    with pytest.raises(ValueError, match="not in the domain"):
        Set[int].model_validate(16).runs(FOUR_BITS)


def test_range_whose_start_follows_its_end_is_rejected() -> None:
    with pytest.raises(ValueError, match="comes after"):
        Set[int].model_validate({"start": 5, "end": 3}).runs(FOUR_BITS)


@pytest.mark.parametrize(
    "raw",
    [
        pytest.param({"start": 2, "end": 2}, id="one value written as a range"),
        pytest.param({"start": 2, "stop": 4}, id="unknown key"),
        pytest.param({"end": 4}, id="no start"),
        pytest.param([], id="empty list"),
        pytest.param(True, id="boolean for an integer"),
        pytest.param("3", id="string for an integer"),
    ],
)
def test_malformed_integer_set_is_rejected(raw: object) -> None:
    with pytest.raises(ValueError):
        Set[int].model_validate(raw)
