from pathlib import Path

import pytest

from bedrock.declaration.main import load
from bedrock.isa.declaration.ea.profile import EaProfileDeclaration
from tests.specification import ISA, item_files

FILES = item_files(ISA.rglob("profile.yaml"))


def test_profiles_of_every_module() -> None:
    assert len(FILES) == 3


@pytest.mark.parametrize("path", FILES, ids=lambda path: str(path.relative_to(ISA)))
def test_every_profile_reads(path: Path) -> None:
    load(EaProfileDeclaration, path)


def test_default_event_is_a_reference() -> None:
    profile = load(EaProfileDeclaration, ISA / "ea/EA/profile.yaml")
    assert profile.compact_bits == 7
    assert profile.default_event.path == ("event", "EXCEPTION", "INVALID_ADDRESSING_FORM")
