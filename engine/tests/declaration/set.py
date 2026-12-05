import pytest

from bedrock.declaration.set import Set


def test_one_value_is_a_set_of_that_value(four_bits: range) -> None:
    assert Set[int].model_validate(1).select(four_bits) == (range(1, 2),)


def test_range_is_a_set_of_its_values(four_bits: range) -> None:
    assert Set[int].model_validate({"start": 3, "end": 5}).select(four_bits) == (range(3, 6),)


def test_list_mixes_values_and_ranges(four_bits: range) -> None:
    assert Set[int].model_validate([0, {"start": 2, "end": 15}]).select(four_bits) == (range(0, 1), range(2, 16))


def test_slices_follow_domain_order_not_written_order(four_bits: range) -> None:
    assert Set[int].model_validate([{"start": 4, "end": 5}, 1]).select(four_bits) == (range(1, 2), range(4, 6))


def test_adjacent_items_form_one_slice(four_bits: range) -> None:
    assert Set[int].model_validate([0, 1, {"start": 2, "end": 3}]).select(four_bits) == (range(0, 4),)


def test_identifier_set_follows_the_collection_order(fp_slots: list[str]) -> None:
    slots = Set[str].model_validate(["FFLAGS", {"start": "F0", "end": "F15"}])
    assert slots.select(fp_slots) == (fp_slots,)


def test_overlapping_items_are_rejected(four_bits: range) -> None:
    with pytest.raises(ValueError, match="appears twice"):
        Set[int].model_validate([0, {"start": 0, "end": 3}]).select(four_bits)


def test_value_outside_the_domain_is_rejected(four_bits: range) -> None:
    with pytest.raises(ValueError, match="not in the domain"):
        Set[int].model_validate(16).select(four_bits)


@pytest.mark.parametrize(
    "raw",
    [
        pytest.param([], id="empty list"),
        pytest.param(True, id="boolean for an integer"),
        pytest.param("3", id="string for an integer"),
        pytest.param([1, {"start": 2, "end": 2}], id="malformed range in a list"),
    ],
)
def test_malformed_integer_set_is_rejected(raw: object) -> None:
    with pytest.raises(ValueError):
        Set[int].model_validate(raw)
