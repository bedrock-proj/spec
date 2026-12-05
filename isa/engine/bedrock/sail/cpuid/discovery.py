"""The selector of the discovery leaf of an extension that has an availability predicate (U-092, U-155)."""

from __future__ import annotations

from dataclasses import dataclass

from bedrock.specification import Isa
from bedrock.unit import Unit


@dataclass(frozen=True)
class DiscoverySail:
    name: str
    width: int
    selector: int


def discoveries(isa: Isa, unit: Unit) -> tuple[DiscoverySail, ...]:
    """The selector of the discovery leaf of `unit`, when it is an extension with an availability predicate."""
    if unit.is_base or unit.availability is None:
        return ()
    return (DiscoverySail(f"cpuid_discovery_{unit.package_name}", isa.word_bits, isa.cpuid_discovery(unit).selector),)
