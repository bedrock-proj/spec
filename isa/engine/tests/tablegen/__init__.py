"""Tests for `bedrock.tablegen` output generation, checkout sync, and `llvm-tblgen` validation."""

from __future__ import annotations

import ast
import re
import shutil
import subprocess
from collections.abc import Mapping
from pathlib import Path

import pytest

from bedrock.declaration.error import LoadError
from bedrock.instruction import Instruction
from bedrock.instruction.operand.control_register import ControlRegisterOperand
from bedrock.instruction.operand.ea import EaOperand
from bedrock.specification import Isa, load_isa
from bedrock.tablegen import generate
from bedrock.tablegen.__main__ import main
from bedrock.tablegen.checkout import GENERATED
from bedrock.tablegen.declaration.entity import identifier
from bedrock.template import consumer_module

SPEC_ROOT = Path(__file__).resolve().parents[4]
TABLEGEN_PKG = SPEC_ROOT / "isa" / "engine" / "bedrock" / "tablegen"
BACKENDS = (
    "register-info",
    "instr-info",
    "subtarget",
    "asm-writer",
    "asm-matcher",
    "disassembler",
    "emitter",
    "searchable-tables",
)


@pytest.fixture(scope="module")
def files(isa_spec: Isa) -> Mapping[str, str]:
    return generate(isa_spec)


def _record(files: Mapping[str, str], name: str) -> str:
    text = files["BedrockGenInstructions.td"]
    start = text.index(f"\ndef {name} ")
    return text[start : text.index("\n}\n", start)]


def _relations(files: Mapping[str, str], name: str) -> list[tuple[str, ...]]:
    return re.findall(
        rf"BedrockOperandRelation<{name}, (\d), (\d+), (\d+), (\d+)>",
        files["BedrockGenInstructions.td"],
    )


def test_same_files_from_the_same_declarations(isa_spec: Isa, files: Mapping[str, str]) -> None:
    assert generate(isa_spec) == files


def test_header_bits_follow_the_declaration(files: Mapping[str, str]) -> None:
    text = _record(files, "ADD_4_0_L")
    assert "let Inst{23-22} = 0b11;" in text
    assert "let Inst{17-11} = 0b0000110;" in text
    assert "let Inst{10-7} = src;" in text
    assert "let Inst{6-0} = dst;" in text
    assert "Inst{21" not in text


def test_ea_operand_as_wide_as_a_register_pair(files: Mapping[str, str]) -> None:
    assert "(ins EAEAW128NoIMM:$memory, RegGENERALPairs:$dst)" in _record(files, "LDP_0_0")


def test_every_listed_instruction_and_no_other() -> None:
    text = generate(load_isa(SPEC_ROOT))["BedrockGenInstructions.td"]
    for name in ("SUB", "CMPXCHG", "FMOVCR", "VGATHER"):
        assert f"\ndef {name}_" in text
    assert "\ndef VADD_" not in text


def test_extension_form_requires_its_feature(files: Mapping[str, str]) -> None:
    assert "let Predicates = [HasFP];" in _record(files, "FADD_0_0_S")


def test_an_operand_kind_without_a_tablegen_module_is_an_error(
    isa_spec: Isa, files: Mapping[str, str], monkeypatch: pytest.MonkeyPatch
) -> None:
    def without_control_registers(model: str, consumer: str) -> str | None:
        return None if model == ControlRegisterOperand.__module__ else consumer_module(model, consumer)

    monkeypatch.setattr("bedrock.tablegen.instruction.operand.consumer_module", without_control_registers)
    with pytest.raises(LoadError, match="no TableGen module takes"):
        generate(isa_spec)


def test_an_immediate_takes_the_values_that_its_declaration_allows(files: Mapping[str, str]) -> None:
    operand = re.search(r"\(ins (\w+):\$src, RegSPFixed:\$dst\)", _record(files, "SUB_2_0_Q"))
    assert operand is not None
    number = re.search(rf"def {operand[1]} : BedrockImmOperand<.*, (\d+)>;", files["BedrockGenOperands.td"])
    assert number is not None
    rows = re.findall(rf"BedrockAllowedValue<{number[1]}, (\d+), (\d+)>", files["BedrockGenOperands.td"])
    assert rows == [("1", "255")]


def test_an_overlap_names_the_operand_numbers_of_its_registers(files: Mapping[str, str]) -> None:
    assert _relations(files, "DIVMODU_0_0_L") == [("0", "6", "7", "0")]


def test_an_overlap_with_an_address_names_its_registers(files: Mapping[str, str]) -> None:
    assert _relations(files, "VGATHER_1_0_L") == [("0", "0", "1", "0"), ("0", "2", "3", "0")]


def test_a_sum_is_less_than_the_bits_of_the_record_size(files: Mapping[str, str]) -> None:
    assert _relations(files, "BFEXTS_0_0_B") == [("1", "0", "1", "8")]
    assert _relations(files, "BFEXTS_0_0_Q") == [("1", "0", "1", "64")]


def test_an_ea_operand_without_width_and_with_immediate_forms_is_an_error(
    isa_spec: Isa, monkeypatch: pytest.MonkeyPatch
) -> None:
    (pmov,) = [inst for inst in isa_spec.all(Instruction) if inst.identity == "PMOV"]
    operand = next(op for op in pmov.forms[0].operands_by_name.values() if isinstance(op, EaOperand))
    monkeypatch.setattr(operand, "exclude", ())
    with pytest.raises(LoadError, match="EA operand src has an immediate form and no fixed width"):
        generate(isa_spec)


def test_check_reports_a_stale_checkout(spec_root: Path, tmp_path: Path) -> None:
    assert main([str(spec_root), "--llvm-project", str(tmp_path)]) == 0
    stale = tmp_path / GENERATED / "BedrockGenRegisters.td"
    stale.write_text("// old\n", encoding="utf-8")
    assert main([str(spec_root), "--llvm-project", str(tmp_path), "--check"]) == 1
    assert stale.read_text(encoding="utf-8") == "// old\n"


def test_check_passes_a_current_checkout(spec_root: Path, tmp_path: Path) -> None:
    assert main([str(spec_root), "--llvm-project", str(tmp_path)]) == 0
    assert main([str(spec_root), "--llvm-project", str(tmp_path), "--check"]) == 0


def test_no_raw_tablegen_syntax_in_python() -> None:
    forbidden = ("def :", " : Bedrock", "let Inst{", "class Bedrock", "defm :", "multiclass ")
    packages = [TABLEGEN_PKG, *SPEC_ROOT.glob("isa/extensions/*/engine/bedrock/*/tablegen")]
    for py_file in sorted(path for package in packages for path in package.rglob("*.py")):
        tree = ast.parse(py_file.read_text(encoding="utf-8"))
        for node in ast.walk(tree):
            if isinstance(node, ast.Constant) and isinstance(node.value, str):
                for marker in forbidden:
                    assert marker not in node.value, f"{py_file.name} embeds TableGen syntax {marker!r}"


@pytest.mark.llvm
def test_unlisted_instructions_pass_llvm_tblgen(isa_spec: Isa, llvm_build: Path, tmp_path: Path) -> None:
    listed_ids = {inst.identity for inst in load_isa(SPEC_ROOT).instructions()}
    unlisted = sorted(inst.identity for inst in isa_spec.instructions() if inst.identity not in listed_ids)
    assert unlisted
    generated = generate(isa_spec)
    for name in unlisted:
        assert f"\ndef {identifier(name)}_" in generated["BedrockGenInstructions.td"]

    cache = (llvm_build / "CMakeCache.txt").read_text(encoding="utf-8")
    home_match = re.search(r"^CMAKE_HOME_DIRECTORY:INTERNAL=(.*)$", cache, re.MULTILINE)
    assert home_match is not None
    source = Path(home_match.group(1))
    target = tmp_path / "Bedrock"
    shutil.copytree(source / "lib/Target/Bedrock", target)
    for name, text in generated.items():
        (target / GENERATED.name / name).write_text(text, encoding="utf-8")

    for backend in BACKENDS:
        run = subprocess.run(
            [
                str(llvm_build / "bin/llvm-tblgen"),
                f"-gen-{backend}",
                "-I",
                str(source / "include"),
                "-I",
                str(target),
                str(target / "Bedrock.td"),
                "-o",
                str(tmp_path / f"{backend}.inc"),
            ],
            capture_output=True,
            text=True,
            check=False,
        )
        assert run.returncode == 0 and not run.stderr, f"-gen-{backend}:\n{run.stderr}"
