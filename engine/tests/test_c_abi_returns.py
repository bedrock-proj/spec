from __future__ import annotations

import pytest
from conftest import CAbiTree, replace

from bedrock.c_abi.abi import CAbiSpec
from bedrock.c_abi.returns import ObjectBytes, Returns
from bedrock.errors import LoadError


def test_twelve_byte_struct_returns_in_r0_then_r1(c_abi_spec: CAbiSpec) -> None:
    returns = c_abi_spec.registry.get("c/abi/RETURN")
    assert isinstance(returns, Returns)
    rule = returns.kinds["aggregate or fixed-length vector of at most 16 bytes"]
    assert isinstance(rule, ObjectBytes)
    assert [register.get().name for register in rule.registers] == ["R0", "R1"]
    assert rule.max_bytes == 16


def test_registers_of_two_groups(c_abi_tree: CAbiTree) -> None:
    root = c_abi_tree.root
    replace(
        root / "c/abi/return.yaml",
        '"128-bit integer, or _BitInt(N) with N from 65 through 128": '
        "{registers: [isa/registers/GENERAL/R0, isa/registers/GENERAL/R1]}",
        '"128-bit integer, or _BitInt(N) with N from 65 through 128": '
        "{registers: [isa/registers/GENERAL/R0, isa/extensions/FP/registers/FLOAT/F1]}",
    )
    with pytest.raises(LoadError, match="128-bit integer"):
        c_abi_tree.load()


def test_registers_that_do_not_follow_each_other(c_abi_tree: CAbiTree) -> None:
    root = c_abi_tree.root
    replace(
        root / "c/abi/return.yaml",
        "imaginary: isa/extensions/FP/registers/FLOAT/F1",
        "imaginary: isa/extensions/FP/registers/FLOAT/F2",
    )
    with pytest.raises(LoadError, match="complex"):
        c_abi_tree.load()


def test_object_bytes_that_the_registers_cannot_hold(c_abi_tree: CAbiTree) -> None:
    root = c_abi_tree.root
    replace(root / "c/abi/return.yaml", "max_bytes: 16", "max_bytes: 24")
    with pytest.raises(LoadError, match="24 bytes in 2 registers of 64 bits"):
        c_abi_tree.load()
