from pathlib import Path

import pytest
from pydantic import ValidationError

from bedrock.declaration.main import load
from bedrock.fp.declaration.instruction.form.payload.float_constant import (
    InstructionFormFloatConstantPayloadOperandDeclaration,
)
from bedrock.fp.declaration.instruction.main import InstructionDeclaration
from tests.specification import ISA

FP = ISA / "extensions/FP"

# VECTORFP builds on FP and adds no instruction keys of its own, so FP's type reads its instructions too.
FILES = sorted(
    [*FP.glob("instructions/*/instruction.yaml"), *(FP.parent / "VECTORFP").glob("instructions/*/instruction.yaml")]
)


def _minimal(**keys: object) -> dict[str, object]:
    form = {"opcode_space": "isa/opcode_space#SHORT", "encoding": "0", "syntax": "NOP"}
    return {"title": "t", "description": "d", "forms": [form], **keys}


def test_instructions_of_fp_and_vectorfp() -> None:
    assert len(FILES) == 87


@pytest.mark.parametrize("path", FILES, ids=lambda path: f"{path.parents[2].name}/{path.parent.name}")
def test_every_instruction_reads(path: Path) -> None:
    load(InstructionDeclaration, path)


def test_fflags_take_the_floating_point_words() -> None:
    fflags = load(InstructionDeclaration, FP / "instructions/FADD/instruction.yaml").fflags
    assert fflags is not None and set(fflags.write.values()) <= {"accrued", "computed", "copied"}
    with pytest.raises(ValidationError):
        InstructionDeclaration.model_validate(_minimal(fflags={"write": {"OF": "zero"}}))


def test_float_constant_payload_gives_each_constant_in_both_sizes() -> None:
    form = load(InstructionDeclaration, FP / "instructions/FMOVCR/instruction.yaml").forms[0]
    (payload,) = form.payload
    assert isinstance(payload, InstructionFormFloatConstantPayloadOperandDeclaration)
    one = next(value for value in payload.values if value.name == "ONE")
    assert (one.value, one.s, one.d) == (0x02, 0x3F800000, 0x3FF0000000000000)


def test_rejects_an_accuracy_contract() -> None:
    with pytest.raises(ValidationError):
        InstructionDeclaration.model_validate(_minimal(accuracy_contract={}))
