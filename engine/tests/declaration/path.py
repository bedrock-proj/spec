"""Unit tests for normalized declaration paths and identifiers."""

from __future__ import annotations

import pytest
from pydantic import BaseModel

from bedrock.declaration.error import LoadError
from bedrock.declaration.path import Path, is_identifier


class _PathHolder(BaseModel):
    target: Path


def test_parse_valid_paths() -> None:
    reg = Path.parse("isa/registers/GENERAL/R0")
    assert reg.segments == ("isa", "registers", "GENERAL", "R0")
    assert reg.fragment is None
    assert reg.leaf == "R0"
    assert reg.parent == Path.parse("isa/registers/GENERAL")
    assert str(reg) == "isa/registers/GENERAL/R0"

    frag = Path.parse("isa/SIZE#Q")
    assert frag.segments == ("isa", "SIZE")
    assert frag.fragment == "Q"
    assert frag.leaf == "Q"
    assert frag.parent == Path.parse("isa/SIZE")
    assert str(frag) == "isa/SIZE#Q"

    nested = Path.parse("isa/event/FRAME#FRAME_CONTROL.FRAME_SIZE")
    assert nested.fragment == "FRAME_CONTROL.FRAME_SIZE"
    assert nested.leaf == "FRAME_SIZE"
    assert nested.parent == Path.parse("isa/event/FRAME#FRAME_CONTROL")
    assert str(nested) == "isa/event/FRAME#FRAME_CONTROL.FRAME_SIZE"


@pytest.mark.parametrize(
    "raw",
    [
        "",
        "/isa",
        "isa/",
        "isa//R0",
        "isa/../R0",
        "isa/./R0",
        "isa/SIZE#",
        "isa#a#b",
        "isa/SIZE#a/b",
        "isa/A#.B",
        "isa/A#B.",
        "isa/A#B..C",
    ],
)
def test_parse_rejects_invalid_paths(raw: str) -> None:
    with pytest.raises(LoadError):
        Path.parse(raw)


def test_child_member_and_with_root() -> None:
    base = Path.parse("isa")
    assert base.child("registers").child("R0").member("BIT") == Path.parse("isa/registers/R0#BIT")
    assert Path.parse("isa/event/FRAME").member("FRAME_CONTROL").member("FRAME_SIZE") == Path.parse(
        "isa/event/FRAME#FRAME_CONTROL.FRAME_SIZE"
    )
    assert Path.parse("registers/R0").with_root(base) == Path.parse("isa/registers/R0")

    with pytest.raises(LoadError):
        Path.parse("isa/SIZE#Q").child("extra")
    with pytest.raises(LoadError):
        Path.parse("isa/SIZE#Q").member("A.B")


def test_pydantic_validation_and_identifier_check() -> None:
    holder = _PathHolder.model_validate({"target": "isa/SIZE#Q"})
    assert holder.target == Path.parse("isa/SIZE#Q")
    assert holder.model_dump() == {"target": "isa/SIZE#Q"}
    assert is_identifier("ABC_123")
    assert not is_identifier("bad-name")
    assert not is_identifier("two words")
