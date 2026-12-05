"""Unit tests for `Instruction`, `InstructionForm`, operands, flags, encoding, and syntax (D5, D7)."""

from __future__ import annotations

from pathlib import Path as FsPath

import pytest
from pydantic import ValidationError

from bedrock.declaration.error import LoadError
from bedrock.declaration.path import Path
from bedrock.instruction import Instruction
from bedrock.instruction.flags import ConditionRead, FlagsEffect
from bedrock.instruction.form import InstructionForm
from bedrock.instruction.operand.control_register import ControlRegisterOperand
from bedrock.instruction.operand.register import RegisterOperand
from bedrock.instruction.operand.register.pair import RegisterPairOperand
from bedrock.instruction.words import FlagEffect, InstructionWords
from bedrock.role import Role
from bedrock.specification import load_isa

SPEC_ROOT = FsPath(__file__).resolve().parents[4]


def test_real_base_instructions_operands_flags_syntax_and_lengths() -> None:
    isa = load_isa(SPEC_ROOT, include_extensions=False)
    words = isa.instruction_words()
    assert isinstance(words, InstructionWords)
    assert words.word_for(FlagEffect.COMPUTED).symbol == "*"

    add_inst = isa.require(Path.parse("isa/instructions/ADD"), Instruction)
    assert not add_inst.flags.affects_flags
    add_bounds = add_inst.forms[1].length_bounds(isa.opcode_space())
    assert add_bounds.min_bytes == 2
    assert add_inst.forms[3].length_bounds(isa.opcode_space()).min_bytes == 5

    adc_inst = isa.require(Path.parse("isa/instructions/ADC"), Instruction)
    assert adc_inst.flags.reads_flags

    callcc_inst = isa.require(Path.parse("isa/instructions/CALLcc"), Instruction)
    assert isinstance(callcc_inst.flags.read, ConditionRead)
    syn = callcc_inst.forms[0].syntax_line(callcc_inst.name, callcc_inst.aliases)
    assert [tbl.name for tbl in syn.mnemonic_tables] == ["cc"]

    ldp_inst = isa.require(Path.parse("isa/instructions/LDP"), Instruction)
    dst_op = ldp_inst.forms[0].operand("dst")
    assert isinstance(dst_op, RegisterPairOperand)
    assert isinstance(dst_op, RegisterOperand)
    assert ldp_inst.forms[0].all_required_cpuid(isa.base_unit, ldp_inst.required_cpuid)

    bfins_inst = isa.require(Path.parse("isa/instructions/BFINS"), Instruction)
    assert bfins_inst.forms[0].sums[0].below == "size"


def test_instruction_validation_errors() -> None:
    isa = load_isa(SPEC_ROOT, include_extensions=False)
    flags_reg = isa.register_by_role(Role.FLAGS)

    with pytest.raises(ValidationError, match="copied flag effect requires a source description"):
        FlagsEffect.model_validate({"write": {"Z": "copied", "N": "zero", "C": "zero", "V": "zero"}})

    bad_flags = FlagsEffect.model_validate({"write": {"BAD": "zero"}})
    with pytest.raises(LoadError, match="unknown flag field"):
        bad_flags.check_against_register(flags_reg, {}, "isa/instructions/BAD")

    with pytest.raises(ValidationError, match="duplicate operand name"):
        InstructionForm.model_validate(
            {
                "opcode_space": "isa/OPCODE_SPACE#SHORT",
                "variants": [{"encoding": "0000000000rrrr"}],
                "fields": {"r": {"name": "src", "kind": "register", "group": "isa/registers/GENERAL"}},
                "fixed": {"src": {"kind": "value", "value": 1}},
            }
        )

    cr_op = ControlRegisterOperand(name="src", kind="control_register")
    with pytest.raises(LoadError, match="requires 16 bits"):
        cr_op.check_payload_bits(8, "bad.cr")
