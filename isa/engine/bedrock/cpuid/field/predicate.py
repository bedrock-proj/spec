"""CPUID predicate bit-field (`kind: predicate`, U-099)."""

from __future__ import annotations

from typing import Literal

from bedrock.layout.field import Field


class PredicateField(Field):
    """Single-bit CPUID feature/availability predicate field."""

    kind: Literal["predicate"] = "predicate"
    value: Literal[0, 1] | None = None
