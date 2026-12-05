"""Unit tests for `SizeDeclaration`, `Size`, and `SizeSet` (`isa/size.yaml`)."""

from __future__ import annotations

from pathlib import Path as FsPath

import pytest
from pydantic import ValidationError

from bedrock.declaration.path import Path
from bedrock.declaration.specification import Spec, resolve_references
from bedrock.size import Size, SizeSet, load_size_declaration

SPEC_ROOT = FsPath(__file__).resolve().parents[3]


class _DummySpec(Spec):
    pass


def test_load_real_base_size_declaration() -> None:
    spec = _DummySpec(SPEC_ROOT, Path.parse("isa"))
    decl = load_size_declaration(spec, "isa", Path.parse("isa"))
    assert decl is not None
    resolve_references(spec)

    q = spec.require(Path.parse("isa/SIZE#Q"), Size)
    assert q.bytes == 8
    assert q.bits == 64

    bwlq = spec.require(Path.parse("isa/SIZE#SIZE_BWLQ"), SizeSet)
    assert bwlq.width == 2
    assert bwlq.values == {"B": 0, "W": 1, "L": 2, "Q": 3}


def test_size_set_rejects_duplicate_code_values() -> None:
    with pytest.raises(ValidationError):
        SizeSet.model_validate(
            {
                "name": "BAD",
                "rows": [
                    {"size": "isa/SIZE#B", "value": 0},
                    {"size": "isa/SIZE#W", "value": 0},
                ],
            }
        )
