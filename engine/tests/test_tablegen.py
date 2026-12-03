"""The TableGen generator: the records it writes and the check of an llvm-project checkout."""

from __future__ import annotations

import re
import shutil
import subprocess
from pathlib import Path

import pytest
from ruamel.yaml import YAML
from unlisted_instructions import DECLARATION, instruction_directories, listed

from bedrock.errors import LoadError
from bedrock.instruction import Instruction
from bedrock.instruction.operand.ea import EaOperand
from bedrock.isa import IsaSpec, load_isa
from bedrock.tablegen import generate as generate_module
from bedrock.tablegen.__main__ import GENERATED, main
from bedrock.tablegen.generate import generate
from bedrock.tablegen.operand.value import ControlRegisterRenderer
from bedrock.tablegen.td import identifier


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


def test_ea_operand_as_wide_as_a_register_pair(files: dict[str, str]) -> None:
    # LDP <ea>, PAIRn loads the 16 bytes of both registers of the pair, so its EA operand reads 128 bits.
    assert "(ins EAEAW128NoIMM:$memory, RegGENERALPairs:$dst)" in record(files, "LDP_0_0")


def test_every_listed_instruction_and_no_other() -> None:
    # The records follow the list files of the spec: the instructions they name and not one they leave out, as VADD.
    text = generate(load_isa(Path(__file__).resolve().parents[2]))["BedrockGenInstructions.td"]
    for name in ("SUB", "CMPXCHG", "FMOVCR", "VGATHER"):
        assert f"\ndef {name}_" in text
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


def relations(files: dict[str, str], name: str) -> list[tuple[str, ...]]:
    return re.findall(rf"BedrockOperandRelation<{name}, (\d), (\d+), (\d+), (\d+)>", files["BedrockGenInstructions.td"])


def test_an_overlap_names_the_operand_numbers_of_its_registers(files: dict[str, str]) -> None:
    # DIVMODU.{B|W|L|Q} <ea>, Rn, Rn: the EA operand src is MCInst operands 0 through 5, so quotient and remainder,
    # which must not name the same register, are 6 and 7.
    assert relations(files, "DIVMODU_0_0_L") == [("0", "6", "7", "0")]


def test_an_overlap_with_an_address_names_its_registers(files: dict[str, str]) -> None:
    # VGATHER.L Pn, Pn, [Vn], Vn: govern and completion (0 and 1) differ, and so do the index of the address (2) and
    # dst (3).
    assert relations(files, "VGATHER_1_0_L") == [("0", "0", "1", "0"), ("0", "2", "3", "0")]


def test_a_sum_is_less_than_the_bits_of_the_record_size(files: dict[str, str]) -> None:
    # BFEXTS.{B|W|L|Q} imm6, imm6, Rn, Rn: lsb (0) and width (1) add to less than the bits of the size.
    assert relations(files, "BFEXTS_0_0_B") == [("1", "0", "1", "8")]
    assert relations(files, "BFEXTS_0_0_Q") == [("1", "0", "1", "64")]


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


# The llvm-tblgen backends that the Bedrock target runs (its CMakeLists.txt).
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


@pytest.mark.llvm
def test_unlisted_instructions_pass_llvm_tblgen(spec: IsaSpec, llvm_build: Path, tmp_path: Path) -> None:
    # The spec fixture registers the instructions that the list files leave out (U-120) with temporary encodings. Their
    # records join the target's hand-written TableGen, and each backend takes them (spec toolchain/llvm-tablegen).
    repo = Path(__file__).resolve().parents[2] / "isa"
    unlisted = sorted(
        YAML(typ="safe").load(member / DECLARATION)["name"]
        for directory, member in instruction_directories(repo)
        if member.name not in listed(directory)
    )
    assert unlisted
    files = generate(spec)
    for name in unlisted:
        assert f"\ndef {identifier(name)}_" in files["BedrockGenInstructions.td"]
    cache = (llvm_build / "CMakeCache.txt").read_text(encoding="utf-8")
    source = Path(re.search(r"^CMAKE_HOME_DIRECTORY:INTERNAL=(.*)$", cache, re.MULTILINE)[1])
    target = tmp_path / "Bedrock"
    shutil.copytree(source / "lib/Target/Bedrock", target)
    for name, text in files.items():
        (target / GENERATED.name / name).write_text(text, encoding="utf-8")
    for backend in BACKENDS:
        run = subprocess.run(
            [
                llvm_build / "bin/llvm-tblgen",
                f"-gen-{backend}",
                "-I",
                source / "include",
                "-I",
                target,
                target / "Bedrock.td",
                "-o",
                tmp_path / f"{backend}.inc",
            ],
            capture_output=True,
            text=True,
            check=False,
        )
        assert run.returncode == 0 and not run.stderr, f"-gen-{backend}:\n{run.stderr}"
