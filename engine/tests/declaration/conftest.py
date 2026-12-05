import pytest


@pytest.fixture
def four_bits() -> range:
    """The values of a 4-bit field."""
    return range(16)


@pytest.fixture
def fp_slots() -> list[str]:
    """The slots of the floating-point user-state record, in their order."""
    return ["FFLAGS", *(f"F{n}" for n in range(16))]
