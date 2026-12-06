from pathlib import Path

import pytest

from bedrock.declaration.main import load
from bedrock.isa.declaration.ea.profile import EaProfileDeclaration
from tests.specification import ISA, item_files

# FP's profile lists FP's forms, which this type rejects; FP reads it with its own profile type.
FILES = item_files([*(ISA / "ea").glob("*/profile.yaml"), *(ISA / "extensions/VECTOR/ea").glob("*/profile.yaml")])


def test_profiles_of_the_modules_with_base_forms() -> None:
    assert [path.parent.name for path in FILES] == ["EA", "VEA"]


@pytest.mark.parametrize("path", FILES, ids=lambda path: str(path.relative_to(ISA)))
def test_every_profile_reads(path: Path) -> None:
    load(EaProfileDeclaration, path.parent)


def test_default_event_is_a_reference() -> None:
    profile = load(EaProfileDeclaration, ISA / "ea/EA")
    assert profile.compact_bits == 7
    assert profile.default_event.path == ("event", "EXCEPTION", "INVALID_ADDRESSING_FORM")
