"""CPUID result field union discriminated by `kind`."""

from __future__ import annotations

from typing import Annotated

from pydantic import Field as PydanticField

from bedrock.cpuid.field.number import NumberField, NumberRange
from bedrock.cpuid.field.predicate import PredicateField

CpuidField = Annotated[PredicateField | NumberField, PydanticField(discriminator="kind")]

__all__ = ["CpuidField", "NumberField", "NumberRange", "PredicateField"]
