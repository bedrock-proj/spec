"""Program loading: the meaning of e_entry (U-159), the page permissions of a loadable segment (U-160), the
processor section flags that decide them, and the state at the program entry (U-164).
"""

from __future__ import annotations

from enum import StrEnum
from typing import Literal, Self

from pydantic import BaseModel, ConfigDict, Field, model_validator

from bedrock.bits.field import BitField
from bedrock.entity import Entity
from bedrock.errors import LoadError
from bedrock.loader.context import LoadContext
from bedrock.loader.kind import DeclarationKind
from bedrock.page_table import Descriptor
from bedrock.ref import Ref
from bedrock.register import Register
from bedrock.value_table.named import TableValue


class EntryKind(StrEnum):
    """What e_entry holds: 0, an absolute pre-segment virtual address, or one relative to the load base."""

    ZERO = "zero"
    ABSOLUTE = "absolute"
    LOAD_BIAS_RELATIVE = "load_bias_relative"


class EntryImage(StrEnum):
    """The image a rule applies to: any image of its file type, or an executable or a shared object of ET_DYN."""

    ANY = "any"
    EXECUTABLE = "executable"
    SHARED_OBJECT = "shared_object"


class TableWords(BaseModel):
    """What the entry point table writes for a kind of e_entry or an image."""

    model_config = ConfigDict(extra="forbid")

    description: str = Field(min_length=1)


class EntryRule(BaseModel):
    """The kind of e_entry of a file type; image tells an executable ET_DYN from a shared object."""

    model_config = ConfigDict(extra="forbid")

    type: Literal["ET_REL", "ET_EXEC", "ET_DYN"]
    image: EntryImage = EntryImage.ANY
    kind: EntryKind

    @model_validator(mode="after")
    def _image(self) -> Self:
        if (self.image is not EntryImage.ANY) != (self.type == "ET_DYN"):
            raise ValueError("an ET_DYN rule names its image, and only an ET_DYN rule does")
        return self


class EntryPointRules(Entity):
    """The meaning of each kind of e_entry, the words of each image, and the kind of each file type."""

    description: str
    kinds: dict[EntryKind, TableWords]
    images: dict[EntryImage, TableWords]
    rules: list[EntryRule]

    @model_validator(mode="after")
    def _once(self) -> Self:
        if set(self.kinds) != set(EntryKind):
            raise ValueError(f"kinds gives the meaning of each kind: {', '.join(EntryKind)}")
        if set(self.images) != set(EntryImage):
            raise ValueError(f"images gives the words of each image: {', '.join(EntryImage)}")
        keys = [(rule.type, rule.image) for rule in self.rules]
        if len(set(keys)) != len(keys):
            raise ValueError("a file type and image has one rule")
        return self


Flag = Literal["PF_R", "PF_W", "PF_X"]


class PermissionMapping(BaseModel):
    """The leaf descriptor that the flags of an accepted PT_LOAD select: its AM value and the fields set to 1."""

    model_config = ConfigDict(extra="forbid")

    flags: list[Flag] = Field(min_length=1)
    am: Ref[TableValue]
    set: list[Ref[BitField]]
    description: str


class SegmentPermissions(Entity):
    """The flags of each PT_LOAD a loader accepts; a loader rejects every other combination."""

    description: str
    mappings: list[PermissionMapping]

    @model_validator(mode="after")
    def _once(self) -> Self:
        combinations = [frozenset(mapping.flags) for mapping in self.mappings]
        if len(set(combinations)) != len(combinations):
            raise ValueError("a combination of flags has one mapping")
        return self


class SegmentPermissionsKind(DeclarationKind[object, SegmentPermissions]):
    def check(self, context: LoadContext, owner: object, permissions: SegmentPermissions) -> None:
        """Each mapping sets fields of one descriptor, and its AM value is a row of a field of that descriptor."""
        descriptors = context.registry.all(Descriptor)
        for mapping in permissions.mappings:
            fields = [ref.get() for ref in mapping.set]
            owner_of = [
                descriptor
                for descriptor in descriptors
                if fields and all(any(field is own for own in descriptor.fields) for field in fields)
            ]
            if not owner_of:
                raise LoadError(f"{permissions.path}: the fields {[f.path for f in fields]} are not of one descriptor")
            row = mapping.am.get()
            if not any(
                field.values is not None and any(row is value for value in field.values.get().rows)
                for field in owner_of[0].fields
            ):
                raise LoadError(f"{permissions.path}: {row.path} is not a value of a field of {owner_of[0].path}")


# The bits of sh_flags that the gABI reserves for processor-specific semantics (System V gABI, Sections, Figure 4-11,
# https://www.sco.com/developers/gabi/latest/ch4.sheader.html, read 2026-12-03).
SHF_MASKPROC = 0xF000_0000


class SectionFlag(BaseModel):
    """A processor-specific section flag: its name, its bits in sh_flags and what a section with it holds."""

    model_config = ConfigDict(extra="forbid")

    name: str = Field(pattern=r"^SHF_[A-Z0-9_]+$")
    value: int = Field(gt=0)
    description: str

    @model_validator(mode="after")
    def _processor_bits(self) -> Self:
        if self.value & ~SHF_MASKPROC:
            raise ValueError(f"{self.name}: {self.value:#x} has a bit outside SHF_MASKPROC")
        return self


class SectionFlags(Entity):
    """The processor-specific section flags that the ABI defines; each other SHF_MASKPROC bit is reserved."""

    description: str
    flags: list[SectionFlag] = Field(min_length=1)

    @model_validator(mode="after")
    def _distinct(self) -> Self:
        for index, flag in enumerate(self.flags):
            for other in self.flags[:index]:
                if flag.name == other.name:
                    raise ValueError(f"{flag.name} has two entries")
                if flag.value & other.value:
                    raise ValueError(f"{other.name} and {flag.name} share a bit")
        return self


class EntryProperty(BaseModel):
    """A row of the program entry state table: the name of the property, and what holds for it at the entry."""

    model_config = ConfigDict(extra="forbid")

    name: str = Field(min_length=1)
    description: str | None = Field(default=None, min_length=1)

    def held(self) -> list[Ref[Register]]:
        """The registers the property is about."""
        return []


class EntryWords(EntryProperty):
    """A property that its description gives in words."""

    @model_validator(mode="after")
    def _words(self) -> Self:
        if self.description is None:
            raise ValueError(f"{self.name}: a property in words has a description")
        return self


class EntryRegister(EntryProperty):
    """A property of one register."""

    target: Ref[Register] = Field(alias="register")

    def held(self) -> list[Ref[Register]]:
        return [self.target]


class EntryStack(EntryRegister):
    """The stack pointer and the alignment of the stack at the entry."""

    align: int = Field(gt=0)


class EntryRegisters(EntryProperty):
    """A property of each of these registers."""

    registers: list[Ref[Register]] = Field(min_length=1)

    def held(self) -> list[Ref[Register]]:
        return self.registers


class EntryState(Entity):
    """The state at the transfer to the entry point, a property per row of the entry state table."""

    description: str
    pc: EntryRegister
    stack: EntryStack
    segments: EntryRegisters
    tls_base: EntryRegister
    readiness: EntryWords
    cleared: EntryRegisters
    stack_payload: EntryWords

    def properties(self) -> list[EntryProperty]:
        """The properties in the order of the entry state table."""
        return [self.pc, self.stack, self.segments, self.tls_base, self.readiness, self.cleared, self.stack_payload]


ENTRY_POINT = DeclarationKind("entry_point", "entry_point.yaml", EntryPointRules)
SEGMENT_PERMISSIONS = SegmentPermissionsKind("segment_permissions", "segment_permissions.yaml", SegmentPermissions)
ENTRY_STATE = DeclarationKind("entry_state", "entry_state.yaml", EntryState)
SECTION_FLAGS = DeclarationKind("section_flags", "section_flags.yaml", SectionFlags)
