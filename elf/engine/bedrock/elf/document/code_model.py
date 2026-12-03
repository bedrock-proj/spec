"""The code model table, and one section per model with its prose and its default relocations."""

from __future__ import annotations

import re

from bedrock.elf.code_model import CodeModels
from bedrock.generator.document import Render


def table(render: Render, models: CodeModels) -> str:
    return render.template("code_models.tex.j2", models=models)


def details(render: Render, models: CodeModels) -> str:
    texts = render.prose(models, "models")
    sections = [
        (name, re.sub(r"[^a-z0-9]+", "-", f"{name} model details"), text, model)
        for (name, model), text in zip(models.models.items(), texts, strict=True)
    ]
    return render.template("code_model_details.tex.j2", sections=sections)
