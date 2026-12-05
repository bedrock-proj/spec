import pytest

from bedrock.declaration.range import Range


def test_range_covers_both_ends(four_bits: range) -> None:
    assert Range[int].model_validate({"start": 3, "end": 5}).find_indices(four_bits) == range(3, 6)


def test_range_without_end_reaches_the_end_of_the_domain(four_bits: range) -> None:
    assert Range[int].model_validate({"start": 1}).find_indices(four_bits) == range(1, 16)


def test_identifier_range_follows_the_collection_order(fp_slots: list[str]) -> None:
    assert Range[str].model_validate({"start": "F0", "end": "F15"}).find_indices(fp_slots) == range(1, 17)


def test_range_whose_start_follows_its_end_is_rejected(four_bits: range) -> None:
    with pytest.raises(ValueError, match="comes after"):
        Range[int].model_validate({"start": 5, "end": 3}).find_indices(four_bits)


def test_end_outside_the_domain_is_rejected(four_bits: range) -> None:
    with pytest.raises(ValueError, match="not in the domain"):
        Range[int].model_validate({"start": 3, "end": 16}).find_indices(four_bits)


@pytest.mark.parametrize(
    "raw",
    [
        pytest.param({"start": 2, "end": 2}, id="one value written as a range"),
        pytest.param({"start": 2, "stop": 4}, id="unknown key"),
        pytest.param({"end": 4}, id="no start"),
        pytest.param({"start": True, "end": 4}, id="boolean for an integer"),
    ],
)
def test_malformed_integer_range_is_rejected(raw: object) -> None:
    with pytest.raises(ValueError):
        Range[int].model_validate(raw)
