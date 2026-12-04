from __future__ import annotations

import pytest
from conftest import CAbiTree, replace

from bedrock.c_abi.abi import CAbiSpec
from bedrock.c_abi.call_relocation import CallForm, CallRelocations
from bedrock.errors import LoadError


def test_call_through_the_plt_uses_plt32s(c_abi_spec: CAbiSpec) -> None:
    calls = c_abi_spec.registry.get("c/abi/CALL_RELOCATION")
    assert isinstance(calls, CallRelocations)
    assert calls.forms[CallForm.PLT].get().name == "R_BEDROCK_PLT32S"


def test_direct_call_with_an_absolute_relocation(c_abi_tree: CAbiTree) -> None:
    root = c_abi_tree.root
    replace(
        root / "c/abi/call_relocation.yaml",
        "direct: elf/relocations/R_BEDROCK_CALL32S",
        "direct: elf/relocations/R_BEDROCK_ABS64",
    )
    with pytest.raises(LoadError, match="R_BEDROCK_ABS64 has no place for the direct call"):
        c_abi_tree.load()


def test_plt_call_with_a_direct_relocation(c_abi_tree: CAbiTree) -> None:
    root = c_abi_tree.root
    replace(
        root / "c/abi/call_relocation.yaml",
        "plt: elf/relocations/R_BEDROCK_PLT32S",
        "plt: elf/relocations/R_BEDROCK_CALL32S",
    )
    with pytest.raises(LoadError, match="the plt call goes through the PLT"):
        c_abi_tree.load()


def test_direct_call_of_another_instruction(c_abi_tree: CAbiTree) -> None:
    root = c_abi_tree.root
    replace(
        root / "c/abi/call_relocation.yaml", "instruction: isa/instructions/CALL", "instruction: isa/instructions/Jcc"
    )
    with pytest.raises(LoadError, match="R_BEDROCK_CALL32S has no place for the direct call"):
        c_abi_tree.load()


def test_call_form_without_its_prose(c_abi_tree: CAbiTree) -> None:
    root = c_abi_tree.root
    (root / "c/abi/plt_short.tex").unlink()
    with pytest.raises(LoadError, match="forms names plt_short"):
        c_abi_tree.load()
