"""Operand kinds beyond registers, sizes and immediates: tables, pairs, targets, addresses and constraints."""

from __future__ import annotations

import shutil
import textwrap
from pathlib import Path

import pytest

from bedrock.errors import LoadError
from bedrock.isa import load_isa

SPEC = Path(__file__).resolve().parents[2]
FEATURES = "isa/cpuid/classes/BASE/leaves/BASE_INSTRUCTIONS/indices/FEATURES"

PROBE = """\
name: PROBE
description: test
privilege: unprivileged
flags: {Z: unchanged, N: unchanged, C: unchanged, V: unchanged}
forms:
  - opcode_space: xxlong
    encoding: "1111111110000001oooxxxrrrr0000000000000000"
    fields:
      o: {name: order, kind: table, table: isa/memory_order, allowed: [RELAXED, SEQCST],
          reason: memory_order_reserved_reclaimed}
      x: {name: pair, kind: register_pair, group: isa/registers/GENERAL, access: read}
      r: {name: record, kind: register, group: isa/registers/GENERAL, role: address, access: read}
    syntax_order: [pair, record]
    overlaps: [{operands: [pair, record], rule: illegal_instruction}]
  - opcode_space: xxlong
    encoding: "111111111000001000000000000000000000000000"
    payload:
      target: {kind: relative_target, bits: 16}
      selector: {kind: control_register, access: read}
    syntax_order: [target, selector]
    required_cpuid: [FEATURE]
  - opcode_space: xxlong
    encoding: "1111111110000011bbbbxxxx000000000000000000"
    fields:
      b: {name: base, kind: register, group: isa/registers/GENERAL, access: read}
      x: {name: index, kind: register, group: isa/registers/GENERAL, access: read}
    payload:
      disp: {kind: displacement, bits: 8, signed: true}
    implicit:
      size: {size: isa/size#Q}
      address: {kind: address, base: base, index: index, scaled: true, displacement: disp, access: read, width: size}
      body: {kind: next_instruction}
    syntax_order: [address, body]
  - opcode_space: xxlong
    encoding: "1111111110000100tttttttt000000000000000000"
    fields:
      t: {name: target, kind: relative_target, excluded: [{start: 0, end: 0}], reason: canonical_form_reclaim}
    syntax_order: [target]
"""


class Tree:
    def __init__(self, root: Path) -> None:
        self.root = root
        shutil.copytree(SPEC / "isa", root / "isa", ignore=shutil.ignore_patterns("__pycache__"))
        self.probe(PROBE)

    def probe(self, body: str) -> None:
        directory = self.root / "isa/instructions/probe"
        directory.mkdir(exist_ok=True)
        (directory / "instruction.yaml").write_text(textwrap.dedent(body).replace("FEATURE", f"{FEATURES}#BF"))
        listing = self.root / "isa/instructions/instruction.yaml"
        if "- probe" not in listing.read_text():
            listing.write_text(listing.read_text() + "- probe\n")

    def replace(self, old: str, new: str) -> None:
        assert old in PROBE
        self.probe(PROBE.replace(old, new))

    def load(self) -> object:
        return load_isa(self.root)


@pytest.fixture
def tree(tmp_path: Path) -> Tree:
    return Tree(tmp_path)


def test_operand_kinds_load(tree: Tree) -> None:
    spec = tree.load()
    probe = spec.registry.get("isa/instructions/PROBE")
    atomic, branch, gather, short = probe.forms
    assert atomic.opcode_key("probe").allowed["o"] == frozenset({0, 4})
    assert atomic.fields.label("o").syntax_place == "order"
    assert atomic.overlaps[0].operands[1].get() is atomic.fields.label("r")
    assert branch.required_cpuid[0].get().name == "BF"
    address = gather.implicit.label("address")
    assert address.index.get() is gather.fields.label("x") and address.displacement.get().bits == 8
    assert short.opcode_key("probe").allowed["t"] == frozenset(range(1, 256))


def test_base_instruction_features_follow_the_groups(tree: Tree) -> None:
    features = tree.load().registry.get(FEATURES)
    names = [field.name for field in features.fields]
    assert names == ["BF", "CRC", "CMPXCHGP", "ATOMIC", "LDSTP", "MADDSUB", "MOVACQREL", "BIC", "REVBIT", "SPECFENCE"]
    assert features.layout.run("A").lsb == 0 and features.layout.run("J").lsb == 9


def test_vectorfp_tzz_sizes() -> None:
    spec = load_isa(SPEC)
    sizes = spec.extensions.label("VECTORFP").content("size").sets.label("SIZE_TZZ_HSD")
    assert [(code.name, code.value, code.target.bytes) for code in sizes.codes] == [
        ("H", 5, 2),
        ("S", 6, 4),
        ("D", 7, 8),
    ]


def test_pair_field_holds_every_pair(tree: Tree) -> None:
    tree.replace('"1111111110000001oooxxxrrrr0000000000000000"', '"11111111000000010oooxxrrrr0000000000000000"')
    with pytest.raises(LoadError, match="field x \\(pair\\) is 2 bits; R8 encodes as 8"):
        tree.load()


def test_required_cpuid_is_a_predicate(tree: Tree) -> None:
    tree.replace(
        "required_cpuid: [FEATURE]",
        "required_cpuid: [isa/cpuid/classes/BASE/leaves/BASE_STATE_RECORDS/indices/REVISIONS#USER_RECORD_REVISION]",
    )
    with pytest.raises(LoadError, match="is a number, not a predicate"):
        tree.load()


def test_overlap_names_operands_of_the_form(tree: Tree) -> None:
    tree.replace("operands: [pair, record]", "operands: [pair, missing]")
    with pytest.raises(LoadError, match="missing is not an operand of this form"):
        tree.load()


def test_allowed_or_excluded(tree: Tree) -> None:
    tree.replace("allowed: [RELAXED, SEQCST],", "allowed: [RELAXED], excluded: [SEQCST],")
    with pytest.raises(LoadError, match="allowed or excluded, not both"):
        tree.load()


def test_address_displacement_follows_a_scaled_index(tree: Tree) -> None:
    tree.replace("scaled: true, ", "")
    with pytest.raises(LoadError, match="a displacement follows a scaled index"):
        tree.load()


def test_address_parts_are_not_listed(tree: Tree) -> None:
    tree.replace("syntax_order: [address, body]", "syntax_order: [address, body, base]")
    with pytest.raises(LoadError, match="must list exactly the operands \\['address', 'body'\\]"):
        tree.load()
