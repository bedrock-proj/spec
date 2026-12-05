"""Code models (U-163): the placement each assumes, its default access, and its default relocations. The long meaning
of each model is the prose file of the model's name beside the declaration.
"""

from __future__ import annotations

from pathlib import Path as FsPath
from typing import Any

from pydantic import Field, field_validator

from bedrock.declaration.entity import Entity
from bedrock.declaration.kind import Kind
from bedrock.declaration.prose import resolve_prose
from bedrock.declaration.reference import Ref
from bedrock.declaration.specification import Spec
from bedrock.declaration.tex_text import TexText
from bedrock.elf.relocation import Relocation


class CodeModel(Entity):
    """A code model: its placement, its default access and its default relocations. Its prose file has its name."""

    placement: TexText = Field(min_length=1)
    access: TexText = Field(min_length=1)
    relocations: tuple[Ref[Relocation], ...] = Field(min_length=1)


class CodeModels(Entity):
    """Each code model, in order, by its name."""

    models: tuple[CodeModel, ...] = Field(min_length=1)

    @field_validator("models", mode="before")
    @classmethod
    def _models(cls, raw: object) -> object:
        """Each `name: {...}` entry of the declaration as a code model whose prose file has that name."""
        if not isinstance(raw, dict):
            return raw
        models: list[dict[str, Any]] = []
        for name, body in raw.items():
            if not isinstance(body, dict):
                raise ValueError(f"code model {name!r} must be a mapping")
            models.append({"name": name, "prose": [name], **body})
        return models

    def register_models(self, spec: Spec) -> None:
        """Bind each model as a member of the declaration with its prose file, and register it."""
        directory = (spec.root / self.source_file).parent
        for model in self.models:
            path = self.path.member(model.identity)
            prose = resolve_prose(model.prose, FsPath(directory), self.source_file, str(path))
            model.bind_location(path, self.source_file, self.owner_path, prose)
            spec.register(model)


CODE_MODELS: Kind[CodeModels] = Kind(model=CodeModels, file="code_models.yaml", required=True)
