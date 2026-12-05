"""The ELF header (U-158): the machine, the baseline e_flags, the e_ident values and the header sizes."""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

from bedrock.declaration.entity import Entity
from bedrock.declaration.kind import Kind

# The gABI constants each e_ident field takes (System V gABI, ELF Header, e_ident,
# https://www.sco.com/developers/gabi/latest/ch4.eheader.html, read 2026-12-03). The NONE values of EI_CLASS, EI_DATA
# and EI_VERSION mark an invalid file and are not among them.
type ElfClass = Literal["ELFCLASS32", "ELFCLASS64"]
type ElfData = Literal["ELFDATA2LSB", "ELFDATA2MSB"]
type ElfVersion = Literal["EV_CURRENT"]
type ElfOsAbi = Literal[
    "ELFOSABI_NONE",
    "ELFOSABI_HPUX",
    "ELFOSABI_NETBSD",
    "ELFOSABI_GNU",
    "ELFOSABI_LINUX",
    "ELFOSABI_SOLARIS",
    "ELFOSABI_AIX",
    "ELFOSABI_IRIX",
    "ELFOSABI_FREEBSD",
    "ELFOSABI_TRU64",
    "ELFOSABI_MODESTO",
    "ELFOSABI_OPENBSD",
    "ELFOSABI_OPENVMS",
    "ELFOSABI_NSK",
    "ELFOSABI_AROS",
    "ELFOSABI_FENIXOS",
    "ELFOSABI_CLOUDABI",
    "ELFOSABI_OPENVOS",
]


class Machine(BaseModel):
    """The e_machine value and its name."""

    model_config = ConfigDict(extra="forbid")

    name: str = Field(pattern=r"^EM_[A-Z0-9_]+$")
    value: int = Field(ge=0, lt=1 << 16)


class OsAbi(BaseModel):
    """The EI_OSABI value of a file (default) and of a file that has an ifunc symbol (gnu)."""

    model_config = ConfigDict(extra="forbid")

    default: ElfOsAbi
    gnu: Literal["ELFOSABI_GNU"]


class Identification(BaseModel):
    """Each e_ident field, in gABI order, and the gABI constant it holds."""

    model_config = ConfigDict(extra="forbid")

    EI_MAG0: Literal["ELFMAG0"]
    EI_MAG1: Literal["ELFMAG1"]
    EI_MAG2: Literal["ELFMAG2"]
    EI_MAG3: Literal["ELFMAG3"]
    EI_CLASS: ElfClass
    EI_DATA: ElfData
    EI_VERSION: ElfVersion
    EI_OSABI: OsAbi
    EI_ABIVERSION: int = Field(ge=0, lt=1 << 8)

    def values(self) -> tuple[tuple[str, tuple[str, ...]], ...]:
        """Each field in gABI order and the values it may hold: both values of EI_OSABI, one value of any other."""
        found: list[tuple[str, tuple[str, ...]]] = []
        for field, value in self:
            found.append((field, (value.default, value.gnu) if isinstance(value, OsAbi) else (str(value),)))
        return tuple(found)


class HeaderSizes(BaseModel):
    """The byte size of the ELF header and of one program and one section header entry."""

    model_config = ConfigDict(extra="forbid")

    e_ehsize: int = Field(gt=0)
    e_phentsize: int = Field(gt=0)
    e_shentsize: int = Field(gt=0)


class Header(Entity):
    """The values the ABI fixes in the ELF header. flags is the e_flags value of the baseline profile."""

    machine: Machine
    flags: int = Field(ge=0, lt=1 << 32)
    identification: Identification
    sizes: HeaderSizes


HEADER: Kind[Header] = Kind(model=Header, file="header.yaml", required=True)
