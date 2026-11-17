"""Fields whose bit positions the engine defines rather than a declaration (manual Figures 16-1 and 16-2)."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class FixedField:
    name: str
    msb: int
    lsb: int
    description: str


# The query selector CPUID reads from its register (manual Table 16-1).
SELECTOR = (
    FixedField("class", 63, 32, "CPUID information class."),
    FixedField("leaf", 31, 16, "Information leaf within the selected class."),
    FixedField("index", 15, 0, "Result index within the selected leaf."),
)
