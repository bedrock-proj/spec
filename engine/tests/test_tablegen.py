"""The TableGen generator: the records it writes and the check of an llvm-project checkout."""

from __future__ import annotations

import re
from pathlib import Path

import pytest

from bedrock.errors import LoadError
from bedrock.instruction import Instruction
from bedrock.instruction.operand.ea import EaOperand
from bedrock.isa import IsaSpec, load_isa
from bedrock.tablegen import generate as generate_module
from bedrock.tablegen.__main__ import GENERATED, main
from bedrock.tablegen.generate import generate
from bedrock.tablegen.operand.value import ControlRegisterRenderer


@pytest.fixture(scope="module")
def files(spec: IsaSpec) -> dict[str, str]:
    return generate(spec)


def record(files: dict[str, str], name: str) -> str:
    text = files["BedrockGenInstructions.td"]
    start = text.index(f"\ndef {name} ")
    return text[start : text.index("\n}\n", start)]


def test_same_files_from_the_same_declarations(spec: IsaSpec, files: dict[str, str]) -> None:
    assert generate(spec) == files


def test_header_bits_follow_the_declaration(files: dict[str, str]) -> None:
    # ADD.{B|W|L|Q} Rn, <ea>: the MEDIUM framing 11LLLL, then 00001 zz ssss eeeeeee, with zz = 10 for L. The length
    # field LLLL stays unset for the code emitter.
    text = record(files, "ADD_4_0_L")
    assert "let Inst{23-22} = 0b11;" in text
    assert "let Inst{17-11} = 0b0000110;" in text
    assert "let Inst{10-7} = src;" in text
    assert "let Inst{6-0} = dst;" in text
    assert "Inst{21" not in text


def test_every_listed_instruction_and_no_other() -> None:
    # The records follow the list files of the spec: the instructions they name and not one they leave out, as VADD.
    text = generate(load_isa(Path(__file__).resolve().parents[2]))["BedrockGenInstructions.td"]
    for listed in ("SUB", "CMPXCHG", "FMOVCR", "VGATHER"):
        assert f"\ndef {listed}_" in text
    assert "\ndef VADD_" not in text


def test_extension_form_requires_its_feature(files: dict[str, str]) -> None:
    assert "let Predicates = [HasFP];" in record(files, "FADD_0_0_S")


def test_operand_without_renderer_is_an_error(spec: IsaSpec, monkeypatch: pytest.MonkeyPatch) -> None:
    # Without the renderer of control register selectors, RDCR has an operand that no renderer takes.
    without = tuple(found for found in generate_module.RENDERERS if not isinstance(found, ControlRegisterRenderer))
    monkeypatch.setattr(generate_module, "RENDERERS", without)
    with pytest.raises(LoadError, match="no TableGen renderer takes operand"):
        generate(spec)


def test_an_immediate_takes_the_values_that_its_declaration_allows(files: dict[str, str]) -> None:
    # SUB.Q imm8, SP allows 1 through 255, so its operand class names a set of exactly those values.
    operand = re.search(r"\(ins (\w+):\$src, RegSPFixed:\$dst\)", record(files, "SUB_2_0_Q"))
    assert operand is not None
    number = re.search(rf"def {operand[1]} : BedrockImmOperand<.*, (\d+)>;", files["BedrockGenOperands.td"])
    assert number is not None
    rows = re.findall(rf"BedrockAllowedValue<{number[1]}, (\d+), (\d+)>", files["BedrockGenOperands.td"])
    assert rows == [("1", "255")]


def test_an_ea_operand_without_width_and_with_immediate_forms_is_an_error(
    spec: IsaSpec, monkeypatch: pytest.MonkeyPatch
) -> None:
    # PMOV's EA takes the width of a predicate register, which the implementation gives, and excludes the immediate
    # form; with that form, the payload of an immediate would have no width.
    (pmov,) = [found for found in spec.registry if isinstance(found, Instruction) and found.name == "PMOV"]
    operand = next(found for found in pmov.forms[0].operands() if isinstance(found, EaOperand))
    monkeypatch.setattr(operand, "exclude", [])
    with pytest.raises(LoadError, match="EA operand src has no width"):
        generate(spec)


def test_check_reports_a_stale_checkout(spec_root: Path, tmp_path: Path) -> None:
    assert main([str(spec_root), "--llvm-project", str(tmp_path)]) == 0
    stale = tmp_path / GENERATED / "BedrockGenRegisters.td"
    stale.write_text("// old\n", encoding="utf-8")
    assert main([str(spec_root), "--llvm-project", str(tmp_path), "--check"]) == 1
    assert stale.read_text(encoding="utf-8") == "// old\n"


def test_check_passes_a_current_checkout(spec_root: Path, tmp_path: Path) -> None:
    assert main([str(spec_root), "--llvm-project", str(tmp_path)]) == 0
    assert main([str(spec_root), "--llvm-project", str(tmp_path), "--check"]) == 0
