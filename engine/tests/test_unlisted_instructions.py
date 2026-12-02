"""The tests check every instruction member directory, whether its listing names it or not (U-120)."""

from __future__ import annotations

from typing import Any

from conftest import SPEC

from bedrock.instruction import Instruction


def test_the_tested_spec_declares_an_instruction_in_every_instruction_directory(spec: Any) -> None:
    declarations = {
        str(path.relative_to(SPEC))
        for pattern in ("isa/instructions/*/instruction.yaml", "isa/extensions/*/instructions/*/instruction.yaml")
        for path in SPEC.glob(pattern)
    }
    loaded = {entity.source_file for entity in spec.registry if isinstance(entity, Instruction)}
    assert loaded == declarations
