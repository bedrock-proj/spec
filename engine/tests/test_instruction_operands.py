"""Operand kinds beyond registers, sizes and immediates: tables, pairs, targets, addresses and constraints."""

from __future__ import annotations

import pytest
from conftest import MakeTree, Tree, with_placeholder_roles

from bedrock.errors import LoadError
from bedrock.instruction import Instruction
from bedrock.instruction.operand.mixin.addressing import AddressingMixin, ScaleBytes, ScaleGroup
from bedrock.isa import IsaSpec
from bedrock.size.kind import SIZE

FEATURES = "isa/cpuid/classes/BASE/BASE_INSTRUCTIONS/FEATURES"

HEADER = """\
description: test
privilege: unprivileged
flags: {write: {Z: unchanged, N: unchanged, C: unchanged, V: unchanged}}
forms:
"""

PROBE = (
    HEADER
    + """\
  - opcode_space: isa/OPCODE_SPACE#XXLONG
    variants:
      - {encoding: "1111111010000001oooxxxrrrr0000000000000000"}
    fields:
      o: {name: order, kind: table, table: isa/MEMORY_ORDER, allowed: [RELAXED, SEQCST]}
      x: {name: pair, kind: register_pair, group: isa/registers/GENERAL}
      r: {name: record, kind: register, group: isa/registers/GENERAL, role: address}
    syntax_order: [pair, record]
    overlaps: [{operands: [pair, record], rule: illegal_instruction}]
  - opcode_space: isa/OPCODE_SPACE#XXLONG
    variants:
      - {encoding: "111111101000001000000000000000000000000000", bits: {target: 16, selector: 16}}
    payload:
      target: {kind: relative_target}
      selector: {kind: control_register}
    syntax_order: [target, selector]
    required_cpuid: [FEATURE]
  - opcode_space: isa/OPCODE_SPACE#XXLONG
    variants:
      - {encoding: "1111111010000100tttttttt000000000000000000"}
    fields:
      t: {name: target, kind: relative_target, excluded: [{start: 0, end: 0}]}
    syntax_order: [target]
"""
)

GATHER = (
    HEADER
    + """\
  - opcode_space: isa/OPCODE_SPACE#XXLONG
    variants:
      - {encoding: "1111111010000011bbbbxxxx000000000000000000", bits: {disp: 8}}
    fields:
      b: {name: base, kind: register, group: isa/registers/GENERAL}
      x: {name: index, kind: register, group: isa/registers/GENERAL}
    payload:
      disp: {kind: displacement, signed: true}
    fixed:
      size: {kind: size, size: isa/SIZE#Q}
      address: {kind: address, base: base, index: index, scaled: true, displacement: disp, width: size}
      body: {kind: next_instruction}
    syntax_order: [address, body]
"""
)


def probe(tree: Tree, body: str = PROBE) -> None:
    tree.write(
        "isa/instructions/probe/instruction.yaml",
        "name: PROBE\ntitle: test\n" + with_placeholder_roles(body.replace("FEATURE", f"{FEATURES}#BF")),
    )


def gather(tree: Tree, body: str = GATHER, unit: str = "isa/extensions/vector") -> None:
    tree.write(
        f"{unit}/instructions/gather/instruction.yaml", "name: GATHER\ntitle: test\n" + with_placeholder_roles(body)
    )


@pytest.fixture
def tree(make_tree: MakeTree) -> Tree:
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
    address = form.fixed.label("address")
    assert address.index.get() is form.fields.label("x") and address.displacement.get() is form.payload.label("disp")


def test_unit_uses_operand_kinds_of_units_it_depends_on(tree: Tree) -> None:
    gather(tree, unit="isa")
    tree.append("isa/instructions/instruction.yaml", "gather")
    with pytest.raises(LoadError, match="operand place and kind 'fixed address' is not one of"):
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


def test_fp_holds_the_tzz_sizes(spec: IsaSpec) -> None:
    sizes = spec.extensions.label("FP").content(SIZE).sets.label("SIZE_TZZ_HSD")
    assert [(row.names()[0], row.value, row.target.bytes) for row in sizes.rows] == [
        ("H", 5, 2),
        ("S", 6, 4),
        ("D", 7, 8),
    ]


def test_pair_field_holds_every_pair(tree: Tree) -> None:
    replace(tree, '"1111111010000001oooxxxrrrr0000000000000000"', '"11111110000000010oooxxrrrr0000000000000000"')
    with pytest.raises(LoadError, match="field x \\(pair\\) is 2 bits; R8 encodes as 8"):
        tree.load()


def test_required_cpuid_is_a_predicate(tree: Tree) -> None:
    replace(
        tree,
        "required_cpuid: [FEATURE]",
        "required_cpuid: [isa/cpuid/classes/IMPLEMENTATION/ADDRESS_WIDTHS/PARAMETERS#PABITS]",
    )
    with pytest.raises(LoadError, match="is a number, not a predicate"):
        tree.load()


def test_overlap_names_operands_of_the_form(tree: Tree) -> None:
    replace(tree, "operands: [pair, record]", "operands: [pair, missing]")
    with pytest.raises(LoadError, match="missing is not an operand of this form"):
        tree.load()


def test_allowed_or_excluded(tree: Tree) -> None:
    replace(tree, "allowed: [RELAXED, SEQCST]}", "allowed: [RELAXED], excluded: [SEQCST]}")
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


def _addressing(spec: IsaSpec, mnemonic: str) -> AddressingMixin:
    (instruction,) = [found for found in spec.registry.all(Instruction) if found.name == mnemonic]
    return next(found for form in instruction.forms for found in form.operands() if isinstance(found, AddressingMixin))


def test_scale_of_a_sized_ea_operand_is_its_width_in_bytes(spec: IsaSpec) -> None:
    # ADD.L 5, [DS:R1 + R2 * 4 + 16]: the scale of the L operand is 4 (Instruction Statements section).
    assert _addressing(spec, "ADD").scale(32, "test") == ScaleBytes(4)


def test_scale_of_an_ea_operand_with_an_implementation_width_is_its_group(spec: IsaSpec) -> None:
    # PMOV's EA operand has the width of a predicate register, which the implementation gives (U-285).
    scale = _addressing(spec, "PMOV").scale(None, "test")
    assert isinstance(scale, ScaleGroup) and scale.group.identity == "PREDICATE"


def test_scale_of_a_vector_address_is_the_element_width(spec: IsaSpec) -> None:
    # VGATHER.B P1, P2, [R1 + V3 * 1], V4: the index is scaled by the element width, 1 byte for B.
    assert _addressing(spec, "VGATHER").scale(8, "test") == ScaleBytes(1)
