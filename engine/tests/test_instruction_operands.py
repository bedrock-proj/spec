"""Operand kinds beyond registers, sizes and immediates: tables, pairs, targets, addresses and constraints."""

from __future__ import annotations

from typing import Any

import pytest
from conftest import Tree

from bedrock.errors import LoadError
from bedrock.size.kind import SIZE

FEATURES = "isa/cpuid/classes/BASE/BASE_INSTRUCTIONS/FEATURES"

HEADER = """\
description: test
privilege: unprivileged
flags: {Z: unchanged, N: unchanged, C: unchanged, V: unchanged}
forms:
"""

PROBE = (
    HEADER
    + """\
  - opcode_space: isa/OPCODE_SPACE#XXLONG
    variants:
      - {encoding: "1111111110000001oooxxxrrrr0000000000000000"}
    fields:
      o: {name: order, kind: table, table: isa/MEMORY_ORDER, allowed: [RELAXED, SEQCST],
          reason: isa/CONSTRAINT_REASON#MEMORY_ORDER_RESERVED_RECLAIMED}
      x: {name: pair, kind: register_pair, group: isa/registers/GENERAL, access: read}
      r: {name: record, kind: register, group: isa/registers/GENERAL, role: address, access: read}
    syntax_order: [pair, record]
    overlaps: [{operands: [pair, record], rule: illegal_instruction}]
  - opcode_space: isa/OPCODE_SPACE#XXLONG
    variants:
      - {encoding: "111111111000001000000000000000000000000000", bits: {target: 16, selector: 16}}
    payload:
      target: {kind: relative_target}
      selector: {kind: control_register, access: read}
    syntax_order: [target, selector]
    required_cpuid: [FEATURE]
  - opcode_space: isa/OPCODE_SPACE#XXLONG
    variants:
      - {encoding: "1111111110000100tttttttt000000000000000000"}
    fields:
      t: {name: target, kind: relative_target, excluded: [{start: 0, end: 0}],
          reason: isa/CONSTRAINT_REASON#CANONICAL_FORM_RECLAIM}
    syntax_order: [target]
"""
)

GATHER = (
    HEADER
    + """\
  - opcode_space: isa/OPCODE_SPACE#XXLONG
    variants:
      - {encoding: "1111111110000011bbbbxxxx000000000000000000", bits: {disp: 8}}
    fields:
      b: {name: base, kind: register, group: isa/registers/GENERAL, access: read}
      x: {name: index, kind: register, group: isa/registers/GENERAL, access: read}
    payload:
      disp: {kind: displacement, signed: true}
    implicit:
      size: {kind: size, size: isa/SIZE#Q}
      address: {kind: address, base: base, index: index, scaled: true, displacement: disp, access: read, width: size}
      body: {kind: next_instruction}
    syntax_order: [address, body]
"""
)


def probe(tree: Tree, body: str = PROBE) -> None:
    tree.write(
        "isa/instructions/probe/instruction.yaml",
        "name: PROBE\ntitle: test\n" + body.replace("FEATURE", f"{FEATURES}#BF"),
    )


def gather(tree: Tree, body: str = GATHER, unit: str = "isa/extensions/vector") -> None:
    tree.write(f"{unit}/instructions/gather/instruction.yaml", "name: GATHER\ntitle: test\n" + body)


@pytest.fixture
def tree(make_tree: Any) -> Tree:
    tree = make_tree()
    probe(tree)
    tree.append("isa/instructions/instruction.yaml", "probe")
    gather(tree)
    tree.append("isa/extensions/vector/instructions/instruction.yaml", "gather")
    return tree


def replace(tree: Tree, old: str, new: str) -> None:
    if old in PROBE:
        probe(tree, PROBE.replace(old, new))
    else:
        assert old in GATHER
        gather(tree, GATHER.replace(old, new))


def test_operand_kinds_load(tree: Tree) -> None:
    spec = tree.load()
    atomic, branch, short = spec.registry.get("isa/instructions/PROBE").forms
    assert atomic.opcode_key(atomic.variants[0], "probe").allowed["o"] == frozenset({0, 4})
    assert atomic.fields.label("o").syntax_place == "order"
    assert atomic.overlaps[0].operands[1].get() is atomic.fields.label("r")
    assert branch.required_cpuid[0].get().name == "BF"
    assert short.opcode_key(short.variants[0], "probe").allowed["t"] == frozenset(range(1, 256))
    (form,) = spec.registry.get("isa/extensions/VECTOR/instructions/GATHER").forms
    address = form.implicit.label("address")
    assert address.index.get() is form.fields.label("x") and address.displacement.get() is form.payload.label("disp")


def test_unit_uses_operand_kinds_of_units_it_depends_on(tree: Tree) -> None:
    gather(tree, unit="isa")
    tree.append("isa/instructions/instruction.yaml", "gather")
    with pytest.raises(LoadError, match="a implicit operand has kind .*, not 'address'"):
        tree.load()


def test_control_register_payload_is_a_selector(tree: Tree) -> None:
    replace(tree, "bits: {target: 16, selector: 16}", "bits: {target: 16, selector: 8}")
    with pytest.raises(LoadError, match="selector is 8 bits; a selector is 16"):
        tree.load()


def test_base_instruction_features_follow_the_groups(tree: Tree) -> None:
    features = tree.load().registry.get(FEATURES)
    names = [field.name for field in features.fields]
    assert names == ["BF", "CRC", "CMPXCHGP", "ATOMIC", "LDSTP", "MADDSUB", "MOVACQREL", "BIC", "REVBIT", "SPECFENCE"]
    assert features.layout.run("A").lsb == 0 and features.layout.run("J").lsb == 9


def test_fp_holds_the_tzz_sizes(spec: Any) -> None:
    sizes = spec.extensions.label("FP").content(SIZE).sets.label("SIZE_TZZ_HSD")
    assert [(row.names()[0], row.value, row.target.bytes) for row in sizes.rows] == [
        ("H", 5, 2),
        ("S", 6, 4),
        ("D", 7, 8),
    ]


def test_pair_field_holds_every_pair(tree: Tree) -> None:
    replace(tree, '"1111111110000001oooxxxrrrr0000000000000000"', '"11111111000000010oooxxrrrr0000000000000000"')
    with pytest.raises(LoadError, match="field x \\(pair\\) is 2 bits; R8 encodes as 8"):
        tree.load()


def test_required_cpuid_is_a_predicate(tree: Tree) -> None:
    replace(
        tree,
        "required_cpuid: [FEATURE]",
        "required_cpuid: [isa/cpuid/classes/BASE/BASE_STATE_RECORDS/REVISIONS#USER_RECORD_REVISION]",
    )
    with pytest.raises(LoadError, match="is a number, not a predicate"):
        tree.load()


def test_overlap_names_operands_of_the_form(tree: Tree) -> None:
    replace(tree, "operands: [pair, record]", "operands: [pair, missing]")
    with pytest.raises(LoadError, match="missing is not an operand of this form"):
        tree.load()


def test_allowed_or_excluded(tree: Tree) -> None:
    replace(tree, "allowed: [RELAXED, SEQCST],", "allowed: [RELAXED], excluded: [SEQCST],")
    with pytest.raises(LoadError, match="allowed or excluded, not both"):
        tree.load()


def test_address_displacement_follows_a_scaled_index(tree: Tree) -> None:
    replace(tree, "scaled: true, ", "")
    with pytest.raises(LoadError, match="a displacement follows a scaled index"):
        tree.load()


def test_address_parts_are_not_listed(tree: Tree) -> None:
    replace(tree, "syntax_order: [address, body]", "syntax_order: [address, body, base]")
    with pytest.raises(LoadError, match="must list exactly the operands \\['address', 'body'\\]"):
        tree.load()
