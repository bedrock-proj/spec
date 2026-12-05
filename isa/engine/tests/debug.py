"""Unit tests for Debug TriggerSlot and TriggerWord loading and validation."""

from __future__ import annotations

from pathlib import Path as FsPath

import pytest

from bedrock.debug import TriggerSlot
from bedrock.declaration.error import LoadError
from bedrock.declaration.kind import Kind
from bedrock.declaration.path import Path
from bedrock.declaration.specification import Spec, load_file
from bedrock.layout.field import Field
from bedrock.size import Size, load_size_declaration

SPEC_ROOT = FsPath(__file__).resolve().parents[3]


class _Spec(Spec):
    pass


def test_load_real_trigger_slot_and_validation() -> None:
    spec = _Spec(SPEC_ROOT, Path.parse("isa"))
    assert load_size_declaration(spec, "isa", Path.parse("isa")) is not None
    word_bits = spec.require(Path.parse("isa/SIZE#Q"), Size).bits

    slot = load_file(
        spec, Kind(model=TriggerSlot, file="debug/trigger_slot.yaml", path_segment="debug"), "isa", Path.parse("isa")
    )
    assert slot is not None
    slot.register_words(spec)
    slot.check_words(word_bits)

    assert [w.identity for w in slot.words] == ["CONFIG", "LOW", "HIGH"]
    assert [w.bank for w in slot.words] == [0, 1, 2]
    assert isinstance(spec.get(Path.parse("isa/debug/TRIGGER_SLOT#CONFIG.VALID")), Field)

    dup = TriggerSlot.model_validate(
        {
            "name": "BAD",
            "words": {
                "A": {"bank": 0},
                "B": {"bank": 0},
            },
        }
    )
    dup.bind_location(Path.parse("isa/debug/BAD"), "bad.yaml", Path.parse("isa"))
    with pytest.raises(LoadError, match="duplicate bank 0"):
        dup.check_words(word_bits)

    with pytest.raises(LoadError, match="layout is 64 bits"):
        slot.check_words(32)
