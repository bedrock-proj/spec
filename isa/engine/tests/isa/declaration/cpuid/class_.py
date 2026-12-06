from pathlib import Path

import pytest

from bedrock.declaration.load_error import DeclarationLoadError
from bedrock.declaration.main import load
from bedrock.isa.declaration.cpuid.class_ import CpuidClassDeclaration
from tests.specification import ISA, item_files

FILES = item_files((ISA / "cpuid").glob("*/class.yaml"))


def test_cpuid_classes() -> None:
    assert [path.parent.name for path in FILES] == ["BASE", "EXTENSION", "IMPLEMENTATION"]


@pytest.mark.parametrize("path", FILES, ids=lambda path: path.parent.name)
def test_every_cpuid_class_reads(path: Path) -> None:
    load(CpuidClassDeclaration, path.parent)


def test_rejects_an_event_class() -> None:
    with pytest.raises(DeclarationLoadError) as raised:
        load(CpuidClassDeclaration, ISA / "event/NMI")
    # `isa/event/NMI` has no `leaf.yaml`, so the class file itself must be among the errors.
    class_errors = [
        error for error in raised.value.exceptions if any(note.endswith("class.yaml") for note in error.__notes__)
    ]
    assert any("extra_forbidden" in str(error) for error in class_errors)
