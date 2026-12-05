"""Unit tests for LaTeX anchor formatting."""

from __future__ import annotations

from bedrock.declaration.path import Path
from bedrock.latex.anchor import anchor


def test_anchor_formats_entity_and_fragment_paths() -> None:
    assert anchor(Path.parse("isa/control_registers/PTCR#TT")) == "bedrock:isa/control_registers/PTCR:TT"
    assert anchor("isa/instructions/MOV+ADD") == "bedrock:isa/instructions/MOV-ADD"
