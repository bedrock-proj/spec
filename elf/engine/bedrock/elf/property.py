"""Program properties: the properties that Bedrock defines in the processor-specific range of GNU property types, the
rule that merges each, and the bits of its 4-byte pr_data.
"""

from __future__ import annotations

from enum import StrEnum
from typing import Self

from pydantic import BaseModel, ConfigDict, Field, model_validator

from bedrock.entity import Entity
from bedrock.errors import LoadError
from bedrock.loader.context import LoadContext
from bedrock.loader.kind import DeclarationKind
from bedrock.ref import Ref
from bedrock.unit import Unit

# The pr_type values that the GNU property note reserves for processor-specific properties (GNU gABI extensions,
# "Program Loading and Dynamic Linking", NT_GNU_PROPERTY_TYPE_0,
# https://www.sourceware.org/gnu-gabi/program-loading-and-dynamic-linking.txt, read 2026-12-03).
GNU_PROPERTY_LOPROC = 0xC000_0000
GNU_PROPERTY_HIPROC = 0xDFFF_FFFF
# The pr_data of each property is a 4-byte unsigned integer (x86-64 psABI, Program Property).
PR_DATA_BITS = 32


class Merge(StrEnum):
    """How a static linker merges the pr_data of a property from its inputs (x86-64 psABI, Program Property)."""

    AND = "and"
    OR = "or"
    OR_AND = "or_and"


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
    extension: Ref[Unit]


class BitSet(BaseModel):
    """The bits that each of its properties holds in pr_data. A bit's number is its position in bits."""

    model_config = ConfigDict(extra="forbid")

    name: str
    properties: list[Property] = Field(min_length=1)
    bits: list[FeatureBit] | list[ExtensionBit] = Field(min_length=1, max_length=PR_DATA_BITS)


class ProgramProperties(Entity):
    """The properties of the NT_GNU_PROPERTY_TYPE_0 note that the ABI defines; each other processor-specific pr_type is
    reserved.
    """

    description: str
    bit_sets: list[BitSet] = Field(min_length=1)

    @model_validator(mode="after")
    def _distinct(self) -> Self:
        names: set[str] = set()
        types: dict[int, str] = {}
        for bit_set in self.bit_sets:
            for prop in bit_set.properties:
                if prop.type in types:
                    raise ValueError(f"{types[prop.type]} and {prop.name} share the type {prop.type:#x}")
                types[prop.type] = prop.name
            for name in [prop.name for prop in bit_set.properties] + [bit.name for bit in bit_set.bits]:
                if name in names:
                    raise ValueError(f"{name} has two entries")
                names.add(name)
        return self


class PropertiesKind(DeclarationKind[object, ProgramProperties]):
    def check(self, context: LoadContext, owner: object, properties: ProgramProperties) -> None:
        """A set of extension bits has one bit for each ISA extension."""
        extensions = [entity for entity in context.registry if isinstance(entity, Unit) and entity.availability]
        for bit_set in properties.bit_sets:
            named = [bit.extension.get() for bit in bit_set.bits if isinstance(bit, ExtensionBit)]
            if not named:
                continue
            for index, unit in enumerate(named):
                if any(unit is other for other in named[:index]):
                    raise LoadError(f"{properties.path}: {unit.path} has two bits in the {bit_set.name}")
            for extension in extensions:
                if not any(extension is unit for unit in named):
                    raise LoadError(f"{properties.path}: {extension.path} has no bit in the {bit_set.name}")


PROPERTIES = PropertiesKind("properties", "properties.yaml", ProgramProperties)
