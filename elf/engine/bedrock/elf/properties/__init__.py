"""Program properties: the properties that Bedrock defines in the processor-specific range of GNU property types, the
rule that merges each, and the bits or the values of its 4-byte pr_data. Each kind of bit is in its own module under
bit/.
"""

from __future__ import annotations

from dataclasses import dataclass
from enum import StrEnum
from typing import Self

from pydantic import BaseModel, ConfigDict, Field, model_validator

from bedrock.declaration.entity import Entity
from bedrock.declaration.error import LoadError
from bedrock.declaration.kind import Kind
from bedrock.declaration.tex_text import TexText
from bedrock.elf.properties.bit import NAME_PATTERN, Bit
from bedrock.elf.properties.bit.extension import ExtensionBit
from bedrock.elf.properties.bit.feature import FeatureBit
from bedrock.specification import Isa

# The pr_type values that the GNU property note reserves for processor-specific properties (GNU gABI extensions,
# "Program Loading and Dynamic Linking", NT_GNU_PROPERTY_TYPE_0,
# https://www.sourceware.org/gnu-gabi/program-loading-and-dynamic-linking.txt, read 2026-12-03).
GNU_PROPERTY_LOPROC = 0xC000_0000
GNU_PROPERTY_HIPROC = 0xDFFF_FFFF
# The pr_data of each property is a 4-byte unsigned integer (x86-64 psABI, Program Property).
PR_DATA_BITS = 32


class Merge(StrEnum):
    """How a static linker merges the pr_data of a property from its inputs (x86-64 psABI, Program Property; equal is
    the AArch64 PAuth ABI rule, "ELF Marking", Base Compatibility Model: inputs combine only when their values match).
    """

    AND = "and"
    OR = "or"
    OR_AND = "or_and"
    EQUAL = "equal"


BIT_MERGES = (Merge.AND, Merge.OR, Merge.OR_AND)


class Property(BaseModel):
    """A property: its name, its pr_type, its merge rule and what it says."""

    model_config = ConfigDict(extra="forbid")

    name: str = Field(pattern=NAME_PATTERN)
    type: int
    merge: Merge
    description: TexText = Field(min_length=1)

    @model_validator(mode="after")
    def _processor_range(self) -> Self:
        if not GNU_PROPERTY_LOPROC <= self.type <= GNU_PROPERTY_HIPROC:
            raise ValueError(f"{self.name}: {self.type:#x} is outside GNU_PROPERTY_LOPROC through GNU_PROPERTY_HIPROC")
        return self


@dataclass(frozen=True)
class NumberedBit:
    """A bit and its number in pr_data."""

    number: int
    bit: Bit


class BitSet(BaseModel):
    """The bits that each of its properties holds in pr_data. A bit's number is its position in bits."""

    model_config = ConfigDict(extra="forbid")

    name: str = Field(min_length=1)
    properties: tuple[Property, ...] = Field(min_length=1)
    bits: tuple[FeatureBit, ...] | tuple[ExtensionBit, ...] = Field(min_length=1, max_length=PR_DATA_BITS)

    @model_validator(mode="after")
    def _bit_merges(self) -> Self:
        for prop in self.properties:
            if prop.merge not in BIT_MERGES:
                raise ValueError(f"{prop.name}: a property of bits merges by and, or or or_and")
        return self

    def numbered(self) -> tuple[NumberedBit, ...]:
        """Each bit with its number."""
        bits: tuple[Bit, ...] = self.bits
        return tuple(NumberedBit(number, bit) for number, bit in enumerate(bits))

    def check(self, isa: Isa, where: str) -> None:
        """A set of extension bits has one bit for each ISA extension. Needs resolved references."""
        named = [bit.extension for bit in self.bits if isinstance(bit, ExtensionBit)]
        if not named:
            return
        paths = [ref.path for ref in named]
        for ref in named:
            if ref.target.is_base:
                raise LoadError(f"{where}: {ref.path} is not an extension")
            if paths.count(ref.path) > 1:
                raise LoadError(f"{where}: {ref.path} has two bits in the {self.name}")
        for unit in isa.units:
            if not unit.is_base and unit.path not in paths:
                raise LoadError(f"{where}: {unit.path} has no bit in the {self.name}")


class NamedValue(BaseModel):
    """A value of pr_data and what it says about the code of an object."""

    model_config = ConfigDict(extra="forbid")

    name: str = Field(pattern=NAME_PATTERN)
    value: int = Field(ge=0, lt=1 << PR_DATA_BITS)
    description: TexText = Field(min_length=1)


class ValueSet(BaseModel):
    """The values that each of its properties holds in pr_data. Its properties merge by equal."""

    model_config = ConfigDict(extra="forbid")

    name: str = Field(min_length=1)
    properties: tuple[Property, ...] = Field(min_length=1)
    values: tuple[NamedValue, ...] = Field(min_length=1)

    @model_validator(mode="after")
    def _equal_merges(self) -> Self:
        for prop in self.properties:
            if prop.merge is not Merge.EQUAL:
                raise ValueError(f"{prop.name}: a property of values merges by equal")
        seen: dict[int, str] = {}
        for named in self.values:
            if named.value in seen:
                raise ValueError(f"{seen[named.value]} and {named.name} share the value {named.value}")
            seen[named.value] = named.name
        return self


class ProgramProperties(Entity):
    """The properties of the NT_GNU_PROPERTY_TYPE_0 note that the ABI defines; each other processor-specific pr_type is
    reserved.
    """

    bit_sets: tuple[BitSet, ...] = Field(min_length=1)
    value_sets: tuple[ValueSet, ...] = ()

    @model_validator(mode="after")
    def _distinct(self) -> Self:
        names: set[str] = set()
        types: dict[int, str] = {}
        for data_set in self.data_sets():
            for prop in data_set.properties:
                if prop.type in types:
                    raise ValueError(f"{types[prop.type]} and {prop.name} share the type {prop.type:#x}")
                types[prop.type] = prop.name
            members: tuple[Bit | NamedValue, ...] = data_set.bits if isinstance(data_set, BitSet) else data_set.values
            for name in [prop.name for prop in data_set.properties] + [member.name for member in members]:
                if name in names:
                    raise ValueError(f"{name} has two entries")
                names.add(name)
        return self

    def data_sets(self) -> tuple[BitSet | ValueSet, ...]:
        """The sets of bits, then the sets of values."""
        return (*self.bit_sets, *self.value_sets)

    def by_type(self) -> tuple[Property, ...]:
        """Each property, in order of pr_type."""
        found = [prop for data_set in self.data_sets() for prop in data_set.properties]
        return tuple(sorted(found, key=lambda prop: prop.type))

    def check(self, isa: Isa) -> None:
        """Check each set of bits against the ISA extensions. Needs resolved references."""
        for bit_set in self.bit_sets:
            bit_set.check(isa, str(self.path))


PROPERTIES: Kind[ProgramProperties] = Kind(model=ProgramProperties, file="properties.yaml", required=True)
