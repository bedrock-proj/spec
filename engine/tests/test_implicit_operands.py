"""Implicit operands: state an instruction uses that has no place in assembler syntax or in an encoding."""

from __future__ import annotations

from typing import Any

import pytest
from conftest import Tree

from bedrock.errors import LoadError

HEADER = """\
description: test
privilege: unprivileged
flags: {write: {Z: unchanged, N: unchanged, C: unchanged, V: unchanged}}
"""

PUSH = """\
implicit:
  stack: {kind: stack, access: write, record: isa/stack_records/PAIR}
  sp: {kind: register, register: isa/registers/SPECIAL/SP}
forms:
  - opcode_space: isa/OPCODE_SPACE#SHORT
    variants:
      - {encoding: "00001000000rrr"}
    fields:
      r: {name: src, kind: register_pair, group: isa/registers/GENERAL}
    syntax_order: [src]
    implicit:
      status: {kind: register, register: isa/registers/STATE/STATUS}
"""


@pytest.fixture
def tree(make_tree: Any) -> Tree:
    return make_tree()


def test_implicit_operands_of_the_mnemonic_and_the_form_load(tree: Tree) -> None:
    tree.instruction("probe", HEADER + PUSH)
    spec = tree.load()
    probe = spec.registry.get("isa/instructions/PROBE")
    (form,) = probe.forms
    stack, sp, status = probe.implicit_operands(form)
    # Manual Table 8-1: PUSHP stores the second register at old SP minus 16 and the first at old SP minus 8.
    placed, size = stack.record.get().layout()
    assert size == 16 and [(slot.name, slot.offset) for slot in placed] == [("SECOND", 0), ("FIRST", 8)]
    assert (sp.target.get().name, status.target.get().name) == ("SP", "STATUS")


def test_a_form_operand_does_not_reuse_an_implicit_name(tree: Tree) -> None:
    tree.instruction("probe", HEADER + PUSH.replace("name: src", "name: sp").replace("[src]", "[sp]"))
    with pytest.raises(LoadError, match="form 0 names operands \\['sp'\\] the instruction declares as implicit"):
        tree.load()


def test_a_form_names_a_register_once(tree: Tree) -> None:
    tree.instruction("probe", HEADER + PUSH.replace("STATE/STATUS", "SPECIAL/SP"))
    with pytest.raises(
        LoadError, match="fixed and implicit operands name \\['isa/registers/SPECIAL/SP'\\] more than once"
    ):
        tree.load()


def test_a_form_uses_the_stack_once(tree: Tree) -> None:
    second = "      frame: {kind: stack, access: read, record: isa/stack_records/VALUE}\n"
    tree.instruction("probe", HEADER + PUSH + second)
    with pytest.raises(LoadError, match="one implicit operand uses the stack"):
        tree.load()


def test_stack_memory_is_read_or_written(tree: Tree) -> None:
    tree.instruction("probe", HEADER + PUSH.replace("access: write, record", "access: read_write, record"))
    with pytest.raises(LoadError, match="record memory is read or written, not both"):
        tree.load()


def test_stack_memory_states_its_access(tree: Tree) -> None:
    tree.instruction("probe", HEADER + PUSH.replace("access: write, ", ""))
    with pytest.raises(LoadError, match="access\n  Field required"):
        tree.load()


SAVE = """\
implicit:
  memory: {kind: memory, address: record, access: write, record: isa/state_records/USER}
forms:
  - opcode_space: isa/OPCODE_SPACE#SHORT
    variants:
      - {encoding: "0000100000rrrr"}
    fields:
      r: {name: record, kind: register, group: isa/registers/GENERAL, role: address}
    syntax_order: [record]
"""


def test_memory_lays_out_the_record_at_an_address_operand(tree: Tree) -> None:
    tree.instruction("probe", HEADER + SAVE)
    probe = tree.load().registry.get("isa/instructions/PROBE")
    (form,) = probe.forms
    (memory,) = probe.implicit_operands(form)
    assert memory.address.get() is form.fields.label("r")
    assert memory.record.get().path == "isa/state_records/USER"


def test_memory_needs_an_address_operand(tree: Tree) -> None:
    tree.instruction("probe", HEADER + SAVE.replace(", role: address}", "}"))
    with pytest.raises(LoadError, match="record holds no address, so memory has no memory to lay out"):
        tree.load()


def test_a_fixed_register_is_not_also_implicit(tree: Tree) -> None:
    fixed = PUSH.replace(
        "    syntax_order: [src]\n    implicit:",
        "    fixed:\n      base: {kind: register, register: isa/registers/SPECIAL/SP}\n"
        "    syntax_order: [src, base]\n    implicit:",
    )
    tree.instruction("probe", HEADER + fixed)
    with pytest.raises(LoadError, match="fixed and implicit operands name \\['isa/registers/SPECIAL/SP'\\]"):
        tree.load()
