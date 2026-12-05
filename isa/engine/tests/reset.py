"""Unit tests for `ResetValue`, `Reset`, `ResetMixin`, and `CopiedReset` resolution."""

from __future__ import annotations

from pathlib import Path as FsPath

import pytest
from pydantic import ValidationError

from bedrock.declaration.entity import Entity
from bedrock.declaration.path import Path
from bedrock.declaration.specification import Spec, resolve_references
from bedrock.reset import (
    CopiedReset,
    ImplementationReset,
    IntegerReset,
    PlatformReset,
    PreservedReset,
    ResetMixin,
)


class _ResetState(Entity, ResetMixin):
    pass


class _DummySpec(Spec):
    pass


def test_reset_parses_all_variants_and_defaults_to_zero() -> None:
    state = _ResetState.model_validate({"name": "S0"})
    assert state.reset.warm == IntegerReset(value=0)
    assert state.reset.cold == IntegerReset(value=0)

    rich = _ResetState.model_validate(
        {
            "name": "S1",
            "reset": {
                "warm": "preserve",
                "cold": "platform",
            },
        }
    )
    assert isinstance(rich.reset.warm, PreservedReset)
    assert isinstance(rich.reset.cold, PlatformReset)

    impl = _ResetState.model_validate({"name": "S2", "reset": {"warm": "implementation", "cold": 42}})
    assert isinstance(impl.reset.warm, ImplementationReset)
    assert impl.reset.cold == IntegerReset(value=42)


def test_reset_rejects_bool_or_invalid_values() -> None:
    with pytest.raises(ValidationError):
        _ResetState.model_validate({"name": "BAD", "reset": {"warm": True}})
    with pytest.raises(ValidationError):
        _ResetState.model_validate({"name": "BAD", "reset": {"cold": "unknown"}})


def test_copied_reset_resolves_target_reset_mixin(tmp_path: FsPath) -> None:
    spec = _DummySpec(tmp_path, Path.parse("isa"))
    bootpc = _ResetState.model_validate({"name": "BOOTPC"})
    bootpc.bind_location(Path.parse("isa/control_registers/BOOTPC"), "bootpc.yaml", Path.parse("isa"))
    pc = _ResetState.model_validate(
        {
            "name": "PC",
            "reset": {
                "warm": {"from": "isa/control_registers/BOOTPC"},
                "cold": {"from": "isa/control_registers/BOOTPC"},
            },
        }
    )
    pc.bind_location(Path.parse("isa/registers/SPECIAL/PC"), "pc.yaml", Path.parse("isa"))
    spec.register(bootpc)
    spec.register(pc)
    resolve_references(spec)

    assert isinstance(pc.reset.warm, CopiedReset)
    assert pc.reset.warm.source.target is bootpc
