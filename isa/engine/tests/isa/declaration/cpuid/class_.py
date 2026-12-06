from pathlib import Path

import pytest
from pydantic import ValidationError

from bedrock.declaration.main import load
from bedrock.isa.declaration.cpuid.class_ import CpuidClassDeclaration
from tests.specification import ISA, item_files

FILES = item_files((ISA / "cpuid").glob("*/class.yaml"))


def test_cpuid_classes() -> None:
    assert [path.parent.name for path in FILES] == ["BASE", "EXTENSION", "IMPLEMENTATION"]


@pytest.mark.parametrize("path", FILES, ids=lambda path: path.parent.name)
def test_every_cpuid_class_reads(path: Path) -> None:
    load(CpuidClassDeclaration, path)


def test_rejects_an_event_class() -> None:
    with pytest.raises(ValidationError):
        load(CpuidClassDeclaration, ISA / "event/NMI/class.yaml")
