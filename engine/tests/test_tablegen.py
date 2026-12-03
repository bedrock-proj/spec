"""The TableGen generator: the records it writes and the check of an llvm-project checkout."""

from __future__ import annotations

from pathlib import Path

import pytest

from bedrock.errors import LoadError
from bedrock.isa import IsaSpec
from bedrock.tablegen import generate as generate_module
from bedrock.tablegen.__main__ import GENERATED, main
from bedrock.tablegen.generate import generate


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


def test_only_the_representative_instructions(files: dict[str, str]) -> None:
    assert "\ndef SUB_" not in files["BedrockGenInstructions.td"]


def test_extension_form_requires_its_feature(files: dict[str, str]) -> None:
    assert "let Predicates = [HasFP];" in record(files, "FADD_0_0_S")


def test_operand_without_renderer_is_an_error(spec: IsaSpec, monkeypatch: pytest.MonkeyPatch) -> None:
    # RDCR has a control register selector, which no renderer takes yet.
    monkeypatch.setattr(generate_module, "REPRESENTATIVE", frozenset({"RDCR"}))
    with pytest.raises(LoadError, match="no TableGen renderer takes operand"):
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
