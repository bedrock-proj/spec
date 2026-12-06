from pathlib import Path

import pytest
from pydantic import ValidationError

from bedrock.declaration.main import load, validate
from bedrock.isa.declaration.event.class_ import ProcessorEventClassDeclaration
from tests.specification import ISA, item_files

FILES = item_files((ISA / "event").glob("*/class.yaml"))


def test_event_classes() -> None:
    assert [path.parent.name for path in FILES] == ["EXCEPTION", "INTERRUPT", "NMI"]


@pytest.mark.parametrize("path", FILES, ids=lambda path: path.parent.name)
def test_every_event_class_reads(path: Path) -> None:
    load(ProcessorEventClassDeclaration, path.parent)


def test_frame_type_is_optional() -> None:
    assert load(ProcessorEventClassDeclaration, ISA / "event/EXCEPTION").frame_type is None
    frame_type = load(ProcessorEventClassDeclaration, ISA / "event/NMI").frame_type
    assert frame_type is not None and frame_type.path == ("event", "frame_types", "BASIC")


def test_rejects_a_cpuid_key() -> None:
    with pytest.raises(ValidationError):
        validate(ProcessorEventClassDeclaration, {"value": 0, "description": "d", "leaf": 0}, ISA / "event/NMI")
