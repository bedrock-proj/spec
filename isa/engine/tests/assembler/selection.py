"""Unit tests for encoding selection, ties, extension hooks, and `python3 -m bedrock.assembler` CLI."""

from __future__ import annotations

import shutil
from pathlib import Path as FsPath
from typing import Literal

import pytest

from bedrock.assembler.__main__ import main
from bedrock.assembler.expression import Integers
from bedrock.assembler.extension import AssemblerExtension, Hole, SpellContext, Spelled, Writing
from bedrock.assembler.selection import Encoding, Template, build_templates, find_ties, taking
from bedrock.assembler.statement import read_statement
from bedrock.ea.form.compact import CompactVariant, IntegerCompactForm
from bedrock.instruction.operand import Operand
from bedrock.register import Register
from bedrock.specification import read_isa

SPEC_ROOT = FsPath(__file__).resolve().parents[4]

PROBE_HEADER = """\
name: PROBE
title: "Probe"
description: Synthetic tie test instruction.
prose: []
privilege: unprivileged
flags: {write: {Z: unchanged, N: unchanged, C: unchanged, V: unchanged}}
operands:
  src: "Pair source."
forms:
"""


def _pair_form(space: str, encoding: str, extra: str = "") -> str:
    return (
        f"  - opcode_space: isa/OPCODE_SPACE#{space}\n"
        f"    variants:\n"
        f'      - {{encoding: "{encoding}"}}\n'
        f"    fields:\n"
        f"      r: {{name: src, kind: register_pair, group: isa/registers/GENERAL, width: isa/SIZE#Q}}\n"
        f"    syntax_order: [src]\n"
        f"{extra}"
    )


SHORT_A = _pair_form("SHORT", "00001000000rrr")
SHORT_B = _pair_form("SHORT", "00001000001rrr")
EXTRASHORT = _pair_form("EXTRASHORT", "0000rrr")
CRC = "    required_cpuid: [isa/cpuid/classes/BASE/BASE_INSTRUCTIONS/FEATURES#CRC]\n"
LONG_A = _pair_form("LONG", "11110000000000000000000rrr")
LONG_B = _pair_form("LONG", "11110000000000000000001rrr")


@pytest.fixture(scope="module")
def base_templates() -> tuple[list[Template], frozenset[str]]:
    isa = read_isa(SPEC_ROOT, include_extensions=False)
    registers = frozenset(entity.name.upper() for entity in isa.entities.values() if isinstance(entity, Register))
    return build_templates(isa), registers


def _taken(found: tuple[list[Template], frozenset[str]], line: str) -> list[Encoding]:
    return taking(found[0], read_statement(line), found[1], 0)


def _choices(encodings: list[Encoding]) -> list[str]:
    return [", ".join(choice for way in enc.ways for choice in way.choices) for enc in encodings]


def _make_base_isa_copy(tmp_path: FsPath) -> FsPath:
    shutil.copytree(SPEC_ROOT / "isa", tmp_path / "isa", ignore=shutil.ignore_patterns("extensions", "engine"))
    return tmp_path


def _probe_ties(tmp_path: FsPath, forms: str) -> list[str]:
    spec_dir = _make_base_isa_copy(tmp_path)
    listing = spec_dir / "isa/instructions/instruction.yaml"
    listing.write_text(listing.read_text(encoding="utf-8") + "- probe\n", encoding="utf-8")
    probe_dir = spec_dir / "isa/instructions/probe"
    probe_dir.mkdir(parents=True, exist_ok=True)
    (probe_dir / "instruction.yaml").write_text(PROBE_HEADER + forms, encoding="utf-8")
    isa = read_isa(spec_dir, include_extensions=False)
    return [tie.describe() for tie in find_ties(build_templates(isa))]


def test_displacement_zero_and_immediate_width_rules(base_templates: tuple[list[Template], frozenset[str]]) -> None:
    encodings = _taken(base_templates, "ADD.L 5, [R1]")
    assert {"GPR", "GPRDISP disp8s"} <= set(_choices(encodings))
    assert _choices(encodings)[0] == "GPR"
    assert "GPR" not in _choices(_taken(base_templates, "ADD.L 5, [R1 + 0]"))

    shortest = _taken(base_templates, "ADD.Q 255, [R1]")[0]
    assert shortest.template.payloads == ("<imm16s>",)


def test_overlap_sum_nested_and_length_requests(base_templates: tuple[list[Template], frozenset[str]]) -> None:
    assert _taken(base_templates, "DIVMODU.Q R1, R2, R2") == []
    assert _taken(base_templates, "DIVMODU.Q R1, R2, R3")

    assert _taken(base_templates, "BFINS.B 7, 1, R1, R2") == []
    assert _taken(base_templates, "BFINS.B 6, 1, R1, R2")

    assert _taken(base_templates, "REPNE R3, (CMP.B R4, [R1++])")

    assert _taken(base_templates, "ADD.Q 8, SP")[0].length == 1
    assert [enc.length for enc in _taken(base_templates, "LEN 8, ADD.Q 8, SP")] == [5, 7]

    for length in (18, 99):
        with pytest.raises(ValueError, match=rf"\b{length}\b"):
            _taken(base_templates, f"LEN {length}, MOV.Q 5, R0")


def test_synthetic_ties_cases(tmp_path: FsPath) -> None:
    two = _probe_ties(tmp_path / "t1", SHORT_A + SHORT_B)
    assert len(two) == 1
    assert two[0].splitlines()[0] == "PROBE PAIR0  (2 bytes)"
    assert "PROBE form 0 00001000000rrr; 2 bytes" in two[0]
    assert "PROBE form 1 00001000001rrr; 2 bytes" in two[0]

    assert _probe_ties(tmp_path / "t2", SHORT_A + SHORT_B + EXTRASHORT) == []

    gated = _probe_ties(tmp_path / "t3", SHORT_A + SHORT_B + EXTRASHORT + CRC)
    assert len(gated) == 1 and gated[0].splitlines()[0] == "PROBE PAIR0  (2 bytes)"

    req = _probe_ties(tmp_path / "t4", LONG_A + LONG_B + SHORT_A)
    assert len(req) == 1 and req[0].splitlines()[0] == "LEN 4, PROBE PAIR0  (4 bytes)"


def test_no_ties_across_base_specification(base_templates: tuple[list[Template], frozenset[str]]) -> None:
    found = find_ties(base_templates[0], frozenset({8, 16, 32, 64}))
    assert not found, "\n".join(tie.describe() for tie in found)


def test_assembler_extension_contract_merge_and_dispatch() -> None:
    class _CustomOp(Operand):
        kind: Literal["custom"] = "custom"

    class _CustomEa(IntegerCompactForm[CompactVariant]):
        kind: Literal["custom_ea"] = "custom_ea"

        def prefix(self) -> str:
            return "c"

        def notation(self, variant: CompactVariant, payload: str | None) -> str:
            return payload or "c"

    def _spell_op(op: _CustomOp, writing: Writing, ctx: SpellContext) -> list[Spelled]:
        return [Spelled((Hole(Integers.point(1), (op.name,)),))]

    def _spell_ea(form: _CustomEa, writing: object, ctx: SpellContext) -> list[Spelled]:
        return []

    merged = AssemblerExtension.merge(
        [
            AssemblerExtension(operands={_CustomOp: _spell_op}),
            AssemblerExtension(ea_forms={_CustomEa: _spell_ea}),
        ]
    )
    assert _CustomOp in merged.operands and _CustomEa in merged.ea_forms


def test_cli_encodings_and_ties(tmp_path: FsPath, capsys: pytest.CaptureFixture[str]) -> None:
    spec_dir = _make_base_isa_copy(tmp_path)

    assert main([str(spec_dir), "ADD.Q 8, SP"]) == 0
    lines = capsys.readouterr().out.splitlines()
    assert lines[0] == "ADD.Q 8, SP"
    assert lines[1].startswith("* ADD form 0 ") and lines[1].endswith("; 1 bytes")
    assert all(line.startswith("  ADD form ") for line in lines[2:])

    assert main([str(spec_dir), "ADD.Q 8, R99"]) == 1
    assert capsys.readouterr().out.splitlines() == ["ADD.Q 8, R99", "  no encoding takes it"]

    assert main([str(spec_dir), "LEN 18, MOV.Q 5, R0"]) == 1
    assert "18" in capsys.readouterr().out

    assert main([str(spec_dir), "--ties"]) == 0
