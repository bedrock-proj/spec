from __future__ import annotations

from pathlib import Path

import pytest
from c_abi_tree import SPEC, c_abi_tree
from elf_tree import replace

from bedrock.c_abi.abi import load_c_abi
from bedrock.c_abi.returns import ObjectBytes, Returns
from bedrock.errors import LoadError


def test_twelve_byte_struct_returns_in_r0_then_r1() -> None:
    returns = load_c_abi(SPEC).registry.get("c/abi/RETURN")
    assert isinstance(returns, Returns)
    rule = returns.kinds["aggregate or fixed-length vector of at most 16 bytes"]
    assert isinstance(rule, ObjectBytes)
    assert [register.get().name for register in rule.registers] == ["R0", "R1"]
    assert rule.max_bytes == 16


def test_registers_of_two_groups(tmp_path: Path) -> None:
    root = c_abi_tree(tmp_path)
    replace(
        root / "c/abi/return.yaml",
        '"128-bit integer, or _BitInt(N) with N from 65 through 128": '
        "{registers: [isa/registers/GENERAL/R0, isa/registers/GENERAL/R1]}",
        '"128-bit integer, or _BitInt(N) with N from 65 through 128": '
        "{registers: [isa/registers/GENERAL/R0, isa/extensions/FP/registers/FLOAT/F1]}",
    )
    with pytest.raises(LoadError, match="128-bit integer"):
        load_c_abi(root)


def test_registers_that_do_not_follow_each_other(tmp_path: Path) -> None:
    root = c_abi_tree(tmp_path)
    replace(
        root / "c/abi/return.yaml",
        "imaginary: isa/extensions/FP/registers/FLOAT/F1",
        "imaginary: isa/extensions/FP/registers/FLOAT/F2",
    )
    with pytest.raises(LoadError, match="complex"):
        load_c_abi(root)


def test_object_bytes_that_the_registers_cannot_hold(tmp_path: Path) -> None:
    root = c_abi_tree(tmp_path)
    replace(root / "c/abi/return.yaml", "max_bytes: 16", "max_bytes: 24")
    with pytest.raises(LoadError, match="24 bytes in 2 registers of 64 bits"):
        load_c_abi(root)
