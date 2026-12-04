"""The encodings that take a line of assembler source (Instruction Statements and Assembly Length sections), the lines
that more than one shortest encoding takes, and the command that shows both.
"""

from __future__ import annotations

from pathlib import Path

import pytest
from conftest import MakeTree, Tree

from bedrock.elf.abi import ElfSpec
from bedrock.elf.relocation import Relocation
from bedrock.isa import read_isa
from bedrock.register import Register
from bedrock.statement.__main__ import main
from bedrock.statement.assemble import Assembler
from bedrock.statement.encodings import Encoding, Template, templates
from bedrock.statement.parse import read, taking
from bedrock.statement.ties import ties

HEADER = """\
description: test
privilege: unprivileged
flags: {write: {Z: unchanged, N: unchanged, C: unchanged, V: unchanged}}
forms:
"""


def form(space: str, encoding: str, extra: str = "") -> str:
    """A form of PROBE that writes one register pair, PAIRn."""
    return f"""\
  - opcode_space: isa/OPCODE_SPACE#{space}
    variants:
      - {{encoding: "{encoding}"}}
    fields:
      r: {{name: src, kind: register_pair, group: isa/registers/GENERAL}}
    syntax_order: [src]
{extra}"""


SHORT_A = form("SHORT", "00001000000rrr")
SHORT_B = form("SHORT", "00001000001rrr")
EXTRASHORT = form("EXTRASHORT", "0000rrr")
CRC = "    required_cpuid: [isa/cpuid/classes/BASE/BASE_INSTRUCTIONS/FEATURES#CRC]\n"
LONG_A = form("LONG", "11110000000000000000000rrr")
LONG_B = form("LONG", "11110000000000000000001rrr")


@pytest.fixture(scope="module")
def spec_templates(spec_root: Path) -> tuple[list[Template], frozenset[str]]:
    spec = read_isa(spec_root)
    registers = frozenset(entity.name.upper() for entity in spec.registry.all(Register))
    return templates(spec.registry), registers


def taken(found: tuple[list[Template], frozenset[str]], line: str) -> list[Encoding]:
    return taking(found[0], read(line), found[1], 0)


def choices(encodings: list[Encoding]) -> list[str]:
    return [", ".join(choice for way in encoding.ways for choice in way.choices) for encoding in encodings]


def test_address_without_its_displacement_takes_a_displacement_of_zero(
    spec_templates: tuple[list[Template], frozenset[str]],
) -> None:
    # ADD.L 5, [R1]: the EA form without a displacement, or GPRDISP with a displacement of 0.
    encodings = taken(spec_templates, "ADD.L 5, [R1]")
    assert {"GPR", "GPRDISP disp8s"} <= set(choices(encodings))
    assert choices(encodings)[0] == "GPR"
    assert "GPR" not in choices(taken(spec_templates, "ADD.L 5, [R1 + 0]"))


def test_value_outside_a_signed_immediate_at_the_operation_width(
    spec_templates: tuple[list[Template], frozenset[str]],
) -> None:
    # In ADD.Q 255, [R1], imm8s gives -1 at width 64, so the value takes imm16s.
    shortest = taken(spec_templates, "ADD.Q 255, [R1]")[0]
    assert shortest.template.payloads == ("<imm16s>",)


def test_operands_that_must_differ(spec_templates: tuple[list[Template], frozenset[str]]) -> None:
    assert taken(spec_templates, "DIVMODU.Q R1, R2, R2") == []
    assert taken(spec_templates, "DIVMODU.Q R1, R2, R3")


def test_floating_point_immediate_by_the_format_that_holds_it(
    spec_templates: tuple[list[Template], frozenset[str]],
) -> None:
    # 0.1 in the S format is a binary32 value; in the D format binary32 does not hold it.
    assert choices(taken(spec_templates, "FADD.S 0.1, F2"))[0] == "IMM immsf"
    assert choices(taken(spec_templates, "FADD.D 0.1, F2")) == ["IMM immdf"]
    assert choices(taken(spec_templates, "FADD.D 0.5, F2"))[0] == "IMM immsf"


def test_instruction_statement_in_parentheses(spec_templates: tuple[list[Template], frozenset[str]]) -> None:
    assert taken(spec_templates, "REPNE R3, (CMP.B R4, [R1++])")


def test_length_request_takes_only_extended_forms(spec_templates: tuple[list[Template], frozenset[str]]) -> None:
    # ADD.Q 8, SP has a 1-byte extrashort form; with LEN 8 only the medium form with imm16s or imm32s takes it.
    assert taken(spec_templates, "ADD.Q 8, SP")[0].length == 1
    assert [encoding.length for encoding in taken(spec_templates, "LEN 8, ADD.Q 8, SP")] == [5, 7]


@pytest.mark.parametrize("length", [18, 99])
def test_length_request_that_the_length_field_cannot_give(
    spec_templates: tuple[list[Template], frozenset[str]], length: int
) -> None:
    # L is 4 bits with base 3 and the value 15 invalid, so it gives 3 through 17 bytes.
    with pytest.raises(ValueError, match=rf"\b{length}\b"):
        taken(spec_templates, f"LEN {length}, MOV.Q 5, R0")


def test_command_reports_a_length_request_that_the_length_field_cannot_give(
    spec_root: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    assert main([str(spec_root), "LEN 18, MOV.Q 5, R0"]) == 1
    assert "18" in capsys.readouterr().out


def probe_ties(tree: Tree, forms: str) -> list[str]:
    tree.instruction("probe", HEADER + forms)
    return [tie.describe() for tie in ties(templates(read_isa(tree.root).registry))]


def test_assembler_rejects_a_line_with_two_shortest_encodings(make_tree: MakeTree) -> None:
    tree = make_tree()
    tree.instruction("probe", HEADER + SHORT_A + SHORT_B)
    assembler = Assembler(read_isa(tree.root).registry)
    with pytest.raises(ValueError, match="2 encodings are the shortest"):
        assembler.assemble("PROBE PAIR0")


def test_two_forms_of_one_length_that_take_one_line(make_tree: MakeTree) -> None:
    (found,) = probe_ties(make_tree(), SHORT_A + SHORT_B)
    assert found.splitlines()[0] == "PROBE PAIR0  (2 bytes)"
    assert "PROBE form 0 00001000000rrr; 2 bytes" in found
    assert "PROBE form 1 00001000001rrr; 2 bytes" in found


def test_a_shorter_form_that_takes_the_lines_leaves_no_tie(make_tree: MakeTree) -> None:
    assert probe_ties(make_tree(), SHORT_A + SHORT_B + EXTRASHORT) == []


def test_a_shorter_form_that_an_extension_gives_does_not_cover(make_tree: MakeTree) -> None:
    (found,) = probe_ties(make_tree(), SHORT_A + SHORT_B + EXTRASHORT + CRC)
    assert found.splitlines()[0] == "PROBE PAIR0  (2 bytes)"


def test_length_request_compares_only_extended_forms(make_tree: MakeTree) -> None:
    # The short form is shorter without a request; with LEN n, only the two long forms encode the line.
    (found,) = probe_ties(make_tree(), LONG_A + LONG_B + SHORT_A)
    assert found.splitlines()[0] == "LEN 4, PROBE PAIR0  (4 bytes)"


def test_no_line_of_the_specification_has_two_shortest_encodings(
    elf_spec: ElfSpec, spec_templates: tuple[list[Template], frozenset[str]]
) -> None:
    # Units add forms to each other's mnemonics and spellings can meet, so the encodings of a line are checked whole. A
    # symbol takes a payload of a width that an ELF ABI relocation has (Assembler Contract chapter).
    relocations = elf_spec.registry.all(Relocation)
    widths = frozenset(found.bits for found in relocations if isinstance(found.bits, int) and found.bits)
    found = ties(spec_templates[0], widths)
    assert not found, "\n".join(tie.describe() for tie in found)


def test_command_shows_the_encodings_and_marks_the_shortest(
    spec_root: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    assert main([str(spec_root), "ADD.Q 8, SP"]) == 0
    lines = capsys.readouterr().out.splitlines()
    assert lines[0] == "ADD.Q 8, SP"
    assert lines[1].startswith("* ADD form 0 ") and lines[1].endswith("; 1 bytes")
    assert all(line.startswith("  ADD form ") for line in lines[2:])


def test_command_reports_a_line_no_encoding_takes(spec_root: Path, capsys: pytest.CaptureFixture[str]) -> None:
    assert main([str(spec_root), "ADD.Q 8, R99"]) == 1
    assert capsys.readouterr().out.splitlines() == ["ADD.Q 8, R99", "  no encoding takes it"]
