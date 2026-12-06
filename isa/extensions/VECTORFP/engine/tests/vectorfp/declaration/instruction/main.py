from pathlib import Path

import pytest
from pydantic import ValidationError

from bedrock.declaration.main import load
from bedrock.vectorfp.declaration.instruction.main import InstructionDeclaration
from tests.specification import ISA

VECTORFP = ISA / "extensions/VECTORFP"
FILES = sorted(VECTORFP.glob("instructions/*/instruction.yaml"))


def test_instructions_of_vectorfp() -> None:
    assert len(FILES) == 37


@pytest.mark.parametrize("path", FILES, ids=lambda path: path.parent.name)
def test_every_instruction_reads(path: Path) -> None:
    load(InstructionDeclaration, path)


def test_fflags_take_the_floating_point_words() -> None:
    fflags = load(InstructionDeclaration, VECTORFP / "instructions/VFADD/instruction.yaml").fflags
    assert fflags is not None and fflags.write["NV"] == "accrued"


def test_rejects_an_accuracy_contract() -> None:
    form = {"opcode_space": "isa/opcode_space#SHORT", "encoding": "0", "syntax": "NOP"}
    with pytest.raises(ValidationError):
        InstructionDeclaration.model_validate(
            {"title": "t", "description": "d", "forms": [form], "accuracy_contract": {}}
        )
