from pathlib import Path

import pytest
from pydantic import ValidationError

from bedrock.declaration.main import load, validate
from bedrock.isa.declaration.event.main import ProcessorEventDeclaration
from tests.specification import ISA, item_files, read_mapping

FILES = item_files(ISA.rglob("event.yaml"))


def test_events_of_every_module() -> None:
    assert len(FILES) == 47


@pytest.mark.parametrize("path", FILES, ids=lambda path: str(path.relative_to(ISA)))
def test_every_event_reads(path: Path) -> None:
    load(ProcessorEventDeclaration, path.parent)


def test_error_code_is_optional() -> None:
    events = [load(ProcessorEventDeclaration, path.parent) for path in FILES]
    assert sum(event.error_code is not None for event in events) == 24


def test_frame_type_is_a_reference() -> None:
    event = load(ProcessorEventDeclaration, ISA / "event/EXCEPTION/ALIGNMENT_FAULT")
    assert event.frame_type.path[:2] == ("event", "frame_types")


def test_rejects_a_saved_pc_it_does_not_know() -> None:
    data = read_mapping(ISA / "event/EXCEPTION/ALIGNMENT_FAULT/event.yaml")
    with pytest.raises(ValidationError):
        validate(ProcessorEventDeclaration, {**data, "saved_pc": "previous"}, ISA / "event/EXCEPTION/ALIGNMENT_FAULT")
