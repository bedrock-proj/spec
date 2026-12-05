"""The relocations of each thread-local storage model (U-163)."""

from __future__ import annotations

from pydantic import BaseModel, ConfigDict, Field

from bedrock.declaration.entity import Entity
from bedrock.declaration.kind import Kind
from bedrock.declaration.reference import Ref
from bedrock.elf.relocation import Relocation


class TlsFamily(BaseModel):
    """A TLS model by its name in words, and the relocations that implement it."""

    model_config = ConfigDict(extra="forbid")

    name: str = Field(min_length=1)
    relocations: tuple[Ref[Relocation], ...] = Field(min_length=1)


class TlsFamilies(Entity):
    """The relocation family of each TLS model."""

    models: tuple[TlsFamily, ...] = Field(min_length=1)


TLS_FAMILIES: Kind[TlsFamilies] = Kind(model=TlsFamilies, file="tls.yaml", required=True)
