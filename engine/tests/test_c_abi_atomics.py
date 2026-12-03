from __future__ import annotations

from pathlib import Path

import pytest
from c_abi_tree import SPEC, c_abi_tree
from elf_tree import replace

from bedrock.c_abi.abi import CAbiSpec, load_c_abi
from bedrock.c_abi.atomic import AtomicLowering, InstructionLowering, Pattern, PatternLowering
from bedrock.c_abi.memory_order import COrders
from bedrock.errors import LoadError


@pytest.fixture(scope="module")
def spec() -> CAbiSpec:
    return load_c_abi(SPEC)


def test_exchange_is_a_cas_loop_or_fetchxchg(spec: CAbiSpec) -> None:
    exchange = spec.registry.get("c/abi/atomic_primitives/atomic_exchange")
    assert isinstance(exchange, AtomicLowering)
    baseline = exchange.lowering
    assert isinstance(baseline, PatternLowering)
    assert (baseline.pattern, baseline.instruction().name) == (Pattern.CAS_LOOP, "CMPXCHG")
    [alternative] = exchange.alternatives
    assert isinstance(alternative, InstructionLowering)
    assert alternative.instruction().name == "FETCHXCHG"


def test_seq_cst_load_has_a_fence_on_each_side(spec: CAbiSpec) -> None:
    orders = spec.registry.get("c/abi/MEMORY_ORDER")
    assert isinstance(orders, COrders)
    load = orders.orders["seq_cst"].load
    assert load is not None
    steps = [step if step == "access" else step.get().name for step in load]
    assert steps == ["AFENCE", "access", "AFENCE"]
    assert orders.orders["seq_cst"].instruction_order.get().name == "SEQCST"


def test_unknown_pattern(tmp_path: Path) -> None:
    root = c_abi_tree(tmp_path)
    replace(root / "c/abi/atomic_primitives/atomic_exchange/primitive.yaml", "pattern: cas_loop", "pattern: ll_sc")
    with pytest.raises(LoadError, match="atomic_exchange"):
        load_c_abi(root)


def test_read_modify_write_that_is_not_atomic(tmp_path: Path) -> None:
    root = c_abi_tree(tmp_path)
    replace(root / "c/abi/rmw_lowerings/atomic_fetch_add/lowering.yaml", "FETCHADD", "ADD")
    with pytest.raises(LoadError, match="ADD has no memory-order operand"):
        load_c_abi(root)


def test_cas_loop_on_an_instruction_without_an_order(tmp_path: Path) -> None:
    root = c_abi_tree(tmp_path)
    replace(
        root / "c/abi/atomic_primitives/atomic_exchange/primitive.yaml",
        "{pattern: cas_loop, uses: isa/instructions/CMPXCHG}",
        "{pattern: cas_loop, uses: isa/instructions/MOV}",
    )
    with pytest.raises(LoadError, match="MOV has no memory-order operand"):
        load_c_abi(root)


def test_orders_out_of_order(tmp_path: Path) -> None:
    root = c_abi_tree(tmp_path)
    replace(root / "c/abi/memory_order.yaml", "  consume:\n", "  consumer:\n")
    with pytest.raises(LoadError, match="consumer"):
        load_c_abi(root)
