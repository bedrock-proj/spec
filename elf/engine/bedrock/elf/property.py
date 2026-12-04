"""Program properties: the properties that Bedrock defines in the processor-specific range of GNU property types, the
rule that merges each, and the bits or the values of its 4-byte pr_data.
"""

from __future__ import annotations

from enum import StrEnum
from typing import Self

from pydantic import BaseModel, ConfigDict, Field, model_validator

from bedrock.elf.words import TableWords
from bedrock.entity import Entity
from bedrock.errors import LoadError
from bedrock.loader.context import LoadContext
from bedrock.loader.kind import DeclarationKind
from bedrock.ref import Ref
from bedrock.unit import ExtensionUnit, extensions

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
    model_config = ConfigDict(extra="forbid")

    name: str = Field(pattern=r"^GNU_PROPERTY_BEDROCK_[A-Z0-9_]+$")
    type: int
    merge: Merge
    description: str

    @model_validator(mode="after")
    def _processor_range(self) -> Self:
        if not GNU_PROPERTY_LOPROC <= self.type <= GNU_PROPERTY_HIPROC:
            raise ValueError(f"{self.name}: {self.type:#x} is outside GNU_PROPERTY_LOPROC through GNU_PROPERTY_HIPROC")
        return self


class FeatureBit(BaseModel):
    """A bit that says what the code of an object does."""

    model_config = ConfigDict(extra="forbid")

    name: str = Field(pattern=r"^GNU_PROPERTY_BEDROCK_[A-Z0-9_]+$")
    description: str


class ExtensionBit(BaseModel):
    """A bit that names an ISA extension."""

    model_config = ConfigDict(extra="forbid")

    name: str = Field(pattern=r"^GNU_PROPERTY_BEDROCK_[A-Z0-9_]+$")
    extension: Ref[ExtensionUnit]


class BitSet(BaseModel):
    """The bits that each of its properties holds in pr_data. A bit's number is its position in bits."""

    model_config = ConfigDict(extra="forbid")

    name: str
    properties: list[Property] = Field(min_length=1)
    bits: list[FeatureBit] | list[ExtensionBit] = Field(min_length=1, max_length=PR_DATA_BITS)

    @model_validator(mode="after")
    def _bit_merges(self) -> Self:
        for prop in self.properties:
            if prop.merge not in BIT_MERGES:
                raise ValueError(f"{prop.name}: a property of bits merges by and, or or or_and")
        return self


class NamedValue(BaseModel):
    """A value of pr_data and what it says about the code of an object."""

    model_config = ConfigDict(extra="forbid")

    name: str = Field(pattern=r"^GNU_PROPERTY_BEDROCK_[A-Z0-9_]+$")
    value: int = Field(ge=0, lt=1 << PR_DATA_BITS)
    description: str


class ValueSet(BaseModel):
    """The values that each of its properties holds in pr_data. Its properties merge by equal."""

    model_config = ConfigDict(extra="forbid")

    name: str
    properties: list[Property] = Field(min_length=1)
    values: list[NamedValue] = Field(min_length=1)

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
    reserved. merges gives the name of each merge rule.
    """

    description: str
    merges: dict[Merge, TableWords]
    bit_sets: list[BitSet] = Field(min_length=1)
    value_sets: list[ValueSet] = Field(default_factory=list)

    @model_validator(mode="after")
    def _distinct(self) -> Self:
        if set(self.merges) != set(Merge):
            raise ValueError(f"merges gives the name of each merge rule: {', '.join(Merge)}")
        names: set[str] = set()
        types: dict[int, str] = {}
        sets: list[BitSet | ValueSet] = [*self.bit_sets, *self.value_sets]
        for data_set in sets:
            for prop in data_set.properties:
                if prop.type in types:
                    raise ValueError(f"{types[prop.type]} and {prop.name} share the type {prop.type:#x}")
                types[prop.type] = prop.name
            members = data_set.bits if isinstance(data_set, BitSet) else data_set.values
            for name in [prop.name for prop in data_set.properties] + [member.name for member in members]:
                if name in names:
                    raise ValueError(f"{name} has two entries")
                names.add(name)
        return self


class PropertiesKind(DeclarationKind[object, ProgramProperties]):
    def check(self, context: LoadContext, owner: object, properties: ProgramProperties) -> None:
        """A set of extension bits has one bit for each ISA extension."""
        for bit_set in properties.bit_sets:
            named = [bit.extension.get() for bit in bit_set.bits if isinstance(bit, ExtensionBit)]
            if not named:
                continue
            for index, unit in enumerate(named):
                if any(unit is other for other in named[:index]):
                    raise LoadError(f"{properties.path}: {unit.path} has two bits in the {bit_set.name}")
            for extension in extensions(context.registry):
                if not any(extension is unit for unit in named):
                    raise LoadError(f"{properties.path}: {extension.path} has no bit in the {bit_set.name}")


PROPERTIES = PropertiesKind("properties", "properties.yaml", ProgramProperties)
