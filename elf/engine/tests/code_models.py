"""Code models (elf-abi/code-models, U-163)."""

from __future__ import annotations

from collections.abc import Callable

import pytest

from bedrock.declaration.error import LoadError
from bedrock.declaration.path import Path
from bedrock.elf.code_models import CodeModels
from bedrock.elf.specification import ElfAbi


def test_models_and_their_relocations(elf: ElfAbi) -> None:
    models = elf.require(Path.parse("elf/CODE_MODELS"), CodeModels)
    assert [model.name for model in models.models] == ["low", "small", "medium", "high", "large"]
    large = models.models[-1]
    assert [ref.target.name for ref in large.relocations][1] == "R_BEDROCK_PCREL64"


def test_each_model_has_the_prose_file_of_its_name(elf: ElfAbi) -> None:
    models = elf.require(Path.parse("elf/CODE_MODELS"), CodeModels)
    assert [prose.file.name for model in models.models for prose in model.prose_files] == [
        f"{model.name}.tex" for model in models.models
    ]
    assert elf.get(Path.parse("elf/CODE_MODELS#medium")) is models.models[2]


def test_missing_relocation(changed: Callable[..., ElfAbi]) -> None:
    with pytest.raises(LoadError, match="unresolved reference elf/relocations/R_BEDROCK_PCREL128"):
        changed(
            (
                "elf/code_models.yaml",
                "      - elf/relocations/R_BEDROCK_PCREL64\n",
                "      - elf/relocations/R_BEDROCK_PCREL128\n",
            )
        )


def test_model_without_its_prose_file(changed: Callable[..., ElfAbi]) -> None:
    with pytest.raises(LoadError, match="'large.tex' does not exist"):
        changed(removed=("elf/large.tex",))
