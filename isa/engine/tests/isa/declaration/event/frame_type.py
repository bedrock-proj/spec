from pathlib import Path

import pytest

from bedrock.declaration.main import load
from bedrock.isa.declaration.event.frame_type import ProcessorEventFrameTypeDeclaration
from tests.specification import ISA, item_files

FILES = item_files(ISA.rglob("frame_type.yaml"))


def test_frame_types() -> None:
    assert len(FILES) == 4


@pytest.mark.parametrize("path", FILES, ids=lambda path: str(path.relative_to(ISA)))
def test_every_frame_type_reads(path: Path) -> None:
    load(ProcessorEventFrameTypeDeclaration, path)


def test_payload_slots_keep_their_order() -> None:
    frame_type = load(ProcessorEventFrameTypeDeclaration, ISA / "event/frame_types/AUXILIARY/frame_type.yaml")
    members = [slot.members for slot in frame_type.payload_slots]
    assert members == [("ERROR_CODE",), ("FAULT_EA",), ("FAULT_LINEAR",), ("EVENT_AUX",)]


def test_basic_has_no_payload_slots() -> None:
    assert load(ProcessorEventFrameTypeDeclaration, ISA / "event/frame_types/BASIC/frame_type.yaml").payload_slots == ()
