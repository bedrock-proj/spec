"""Unit tests for OpcodeSpace framing, class partitions, lengths, and encoding validation."""

from __future__ import annotations

from pathlib import Path as FsPath

import pytest
from pydantic import ValidationError

from bedrock.declaration.error import LoadError
from bedrock.declaration.key.pattern import Pattern
from bedrock.declaration.kind import Kind
from bedrock.declaration.path import Path
from bedrock.declaration.specification import Spec, load_file
from bedrock.event import Event, SavedPc
from bedrock.event.frame.type import FrameType
from bedrock.opcode_space import OpcodeSpace, Space

SPEC_ROOT = FsPath(__file__).resolve().parents[3]


class _Spec(Spec):
    pass


def test_load_real_opcode_space_and_encoding_checks() -> None:
    spec = _Spec(SPEC_ROOT, Path.parse("isa"))
    space_table = load_file(
        spec, Kind(model=OpcodeSpace, file="opcode_space.yaml", path_segment=""), "isa", Path.parse("isa")
    )
    assert space_table is not None
    space_table.register_spaces(spec)

    # Bind dummy Event targets to confirm all five event Refs exist and resolve cleanly
    ft = FrameType.model_validate({"name": "BASIC", "code": 0})
    ft.bind_location(Path.parse("isa/event/frame_types/BASIC"), "ft.yaml", Path.parse("isa"))
    for ref in (
        space_table.default_event,
        space_table.reserved_value_event,
        space_table.unavailable_event,
        space_table.operand_relation_event,
        space_table.truncated_event,
    ):
        ev = Event.model_validate(
            {
                "name": ref.path.leaf,
                "selector": 1,
                "frame_type": "isa/event/frame_types/BASIC",
                "saved_pc": SavedPc.INSTRUCTION,
            }
        )
        ev.bind_location(ref.path, "ev.yaml", Path.parse("isa"))
        ev.frame_type.resolve(ft)
        ref.resolve(ev)

    assert len(space_table.spaces) == 7
    assert space_table.length_bits == 6
    assert space_table.max_length == 17

    medium = spec.require(Path.parse("isa/OPCODE_SPACE#MEDIUM"), Space)
    assert space_table.framing(medium, 5) == Pattern("110010")
    assert space_table.header(medium) == Pattern("11LLLLccccccccxx")

    space_table.check_encoding(medium, Pattern("00000001" + "0" * 10), "test_ok")

    with pytest.raises(LoadError, match="outside MEDIUM"):
        space_table.check_encoding(medium, Pattern("11111111" + "0" * 10), "test_oob")

    custom = spec.require(Path.parse("isa/OPCODE_SPACE#CUSTOM"), Space)
    with pytest.raises(LoadError, match="reserved for custom"):
        space_table.check_encoding(custom, Pattern("11111111" + "0" * 26), "test_custom")


def test_opcode_space_validation_errors() -> None:
    with pytest.raises(ValidationError, match="also selects"):
        OpcodeSpace.model_validate(
            {
                "name": "BAD",
                "default_event": "isa/E1",
                "reserved_value_event": "isa/E1",
                "unavailable_event": "isa/E1",
                "operand_relation_event": "isa/E1",
                "truncated_event": "isa/E1",
                "length": {"field": "L", "base": 3},
                "class_bits": 8,
                "spaces": {
                    "A": {"framing": "11LL", "bits": 12, "classes": [{"start": 0, "end": 5}]},
                    "B": {"framing": "11LL", "bits": 12, "classes": [{"start": 5, "end": 6}]},
                },
            }
        )
