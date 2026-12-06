from pathlib import Path

import pytest
from pydantic import ValidationError

from bedrock.declaration.main import load, validate
from bedrock.isa.declaration.event.class_augments import ProcessorEventClassAugmentsDeclaration
from bedrock.isa.declaration.event.extension_class_directory import ProcessorEventExtensionClassDirectoryDeclaration
from tests.specification import ISA, read_mapping

FILES = sorted((ISA / "extensions").glob("*/event/*/class.yaml"))


def test_augments_classes() -> None:
    assert [str(path.parent.relative_to(ISA)) for path in FILES] == [
        "extensions/CFI/event/EXCEPTION",
        "extensions/FP/event/EXCEPTION",
        "extensions/VECTOR/event/EXCEPTION",
    ]


@pytest.mark.parametrize("path", FILES, ids=lambda path: str(path.relative_to(ISA)))
def test_every_augments_class_reads(path: Path) -> None:
    assert load(ProcessorEventClassAugmentsDeclaration, path.parent).augments.path == ("event", "EXCEPTION")


def test_an_extension_class_directory_reads_its_class() -> None:
    directory = load(ProcessorEventExtensionClassDirectoryDeclaration, ISA / "extensions/FP/event/EXCEPTION")
    assert directory.class_.augments.path == ("event", "EXCEPTION")
    assert directory.events.names == ["FLOATING_POINT_EXCEPTION"]


def test_rejects_a_key_of_the_class() -> None:
    data = read_mapping(ISA / "extensions/FP/event/EXCEPTION/class.yaml")
    with pytest.raises(ValidationError):
        validate(ProcessorEventClassAugmentsDeclaration, {**data, "value": 0})
