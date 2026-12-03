from __future__ import annotations

from pathlib import Path

import pytest
from elf_tree import SPEC, elf_tree, replace

from bedrock.elf.abi import load_elf
from bedrock.elf.code_model import CodeModels
from bedrock.errors import LoadError


def test_models_and_their_relocations() -> None:
    models = load_elf(SPEC).registry.get("elf/CODE_MODELS")
    assert isinstance(models, CodeModels)
    assert list(models.models) == ["low", "small", "medium", "high", "large"]
    assert [ref.get().name for ref in models.models["large"].relocations][1] == "R_BEDROCK_PCREL64"


def test_missing_relocation(tmp_path: Path) -> None:
    root = elf_tree(tmp_path)
    replace(
        root / "elf/code_models.yaml",
        "      - elf/relocations/R_BEDROCK_PCREL64\n",
        "      - elf/relocations/R_BEDROCK_PCREL128\n",
    )
    with pytest.raises(LoadError, match="PCREL128: no declaration"):
        load_elf(root)


def test_each_model_names_its_prose_file() -> None:
    models = load_elf(SPEC).registry.get("elf/CODE_MODELS")
    assert isinstance(models, CodeModels)
    assert models.prose_files_of("models") == tuple(f"elf/{name}.tex" for name in models.models)


def test_model_without_its_prose_file(tmp_path: Path) -> None:
    root = elf_tree(tmp_path)
    (root / "elf/large.tex").unlink()
    with pytest.raises(LoadError, match="models names large"):
        load_elf(root)
