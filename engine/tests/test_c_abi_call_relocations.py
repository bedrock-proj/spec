from __future__ import annotations

from pathlib import Path

import pytest
from c_abi_tree import SPEC, c_abi_tree
from elf_tree import replace

from bedrock.c_abi.abi import load_c_abi
from bedrock.c_abi.call_relocation import CallForm, CallRelocations
from bedrock.errors import LoadError


def test_call_through_the_plt_uses_plt32s() -> None:
    calls = load_c_abi(SPEC).registry.get("c/abi/CALL_RELOCATION")
    assert isinstance(calls, CallRelocations)
    assert calls.forms[CallForm.PLT].get().name == "R_BEDROCK_PLT32S"


def test_direct_call_with_an_absolute_relocation(tmp_path: Path) -> None:
    root = c_abi_tree(tmp_path)
    replace(
        root / "c/abi/call_relocation.yaml",
        "direct: elf/relocations/R_BEDROCK_CALL32S",
        "direct: elf/relocations/R_BEDROCK_ABS64",
    )
    with pytest.raises(LoadError, match="R_BEDROCK_ABS64 has no place for the direct call"):
        load_c_abi(root)


def test_plt_call_with_a_direct_relocation(tmp_path: Path) -> None:
    root = c_abi_tree(tmp_path)
    replace(
        root / "c/abi/call_relocation.yaml",
        "plt: elf/relocations/R_BEDROCK_PLT32S",
        "plt: elf/relocations/R_BEDROCK_CALL32S",
    )
    with pytest.raises(LoadError, match="the plt call goes through the PLT"):
        load_c_abi(root)


def test_direct_call_of_another_instruction(tmp_path: Path) -> None:
    root = c_abi_tree(tmp_path)
    replace(
        root / "c/abi/call_relocation.yaml", "instruction: isa/instructions/CALL", "instruction: isa/instructions/Jcc"
    )
    with pytest.raises(LoadError, match="R_BEDROCK_CALL32S has no place for the direct call"):
        load_c_abi(root)


def test_call_form_without_its_prose(tmp_path: Path) -> None:
    root = c_abi_tree(tmp_path)
    (root / "c/abi/plt_short.tex").unlink()
    with pytest.raises(LoadError, match="forms names plt_short"):
        load_c_abi(root)
