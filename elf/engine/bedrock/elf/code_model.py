"""Code models (U-163): the placement each assumes, its default access, and its default relocations. The long meaning
of each model is the prose file of the same name beside the declaration.
"""

from __future__ import annotations

from typing import ClassVar

from pydantic import BaseModel, ConfigDict, Field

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
    """Each code model by its name. The name of each model names its prose file, <name>.tex beside the declaration."""

    description: str
    models: dict[str, CodeModel] = Field(min_length=1)

    prose_fields: ClassVar[tuple[str, ...]] = ("prose", "models")


CODE_MODELS = DeclarationKind("code_models", "code_models.yaml", CodeModels)
