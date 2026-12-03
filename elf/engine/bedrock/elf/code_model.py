"""Code models (U-163): the placement each assumes, its default access, and its default relocations. The long meaning
of each model is the prose file of the same name beside the declaration.
"""

from __future__ import annotations

from typing import Self

from pydantic import BaseModel, ConfigDict, Field, model_validator

from bedrock.elf.relocation import Relocation
from bedrock.entity import Entity
from bedrock.loader.kind import DeclarationKind
from bedrock.ref import Ref


class CodeModel(BaseModel):
    model_config = ConfigDict(extra="forbid")

    placement: str
    access: str
    relocations: list[Ref[Relocation]] = Field(min_length=1)


class CodeModels(Entity):
    """Each code model by its name; prose names one file per model, in model order."""

    description: str
    models: dict[str, CodeModel] = Field(min_length=1)

    @model_validator(mode="after")
    def _prose(self) -> Self:
        if list(self.prose) != list(self.models):
            raise ValueError("prose names the file of each model, in model order")
        return self


CODE_MODELS = DeclarationKind("code_models", "code_models.yaml", CodeModels)
