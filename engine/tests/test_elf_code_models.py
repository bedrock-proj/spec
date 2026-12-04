from __future__ import annotations

import pytest
from conftest import ElfTree, replace

from bedrock.elf.abi import ElfSpec
from bedrock.elf.code_model import CodeModels
from bedrock.errors import LoadError


def test_models_and_their_relocations(elf_spec: ElfSpec) -> None:
    models = elf_spec.registry.get("elf/CODE_MODELS")
    assert isinstance(models, CodeModels)
    assert list(models.models) == ["low", "small", "medium", "high", "large"]
    assert [ref.get().name for ref in models.models["large"].relocations][1] == "R_BEDROCK_PCREL64"


def test_missing_relocation(elf_tree: ElfTree) -> None:
    root = elf_tree.root
    replace(
        root / "elf/code_models.yaml",
        "      - elf/relocations/R_BEDROCK_PCREL64\n",
        "      - elf/relocations/R_BEDROCK_PCREL128\n",
    )
    with pytest.raises(LoadError, match="PCREL128: no declaration"):
        elf_tree.load()


def test_each_model_names_its_prose_file(elf_spec: ElfSpec) -> None:
    models = elf_spec.registry.get("elf/CODE_MODELS")
    assert isinstance(models, CodeModels)
    assert models.prose_files_of("models") == tuple(f"elf/{name}.tex" for name in models.models)


def test_model_without_its_prose_file(elf_tree: ElfTree) -> None:
    root = elf_tree.root
    (root / "elf/large.tex").unlink()
    with pytest.raises(LoadError, match="models names large"):
        elf_tree.load()
