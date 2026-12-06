from pathlib import Path

import pytest
from pydantic import ValidationError

from bedrock.declaration.main import load, validate
from bedrock.vector.declaration.instruction.main import InstructionDeclaration
from tests.specification import ISA, read_mapping, replaced

VECTOR = ISA / "extensions/VECTOR"
FILES = sorted(VECTOR.glob("instructions/*/instruction.yaml"))


def test_instructions_of_vector() -> None:
    assert len(FILES) == 101


@pytest.mark.parametrize("path", FILES, ids=lambda path: path.parent.name)
def test_every_instruction_reads(path: Path) -> None:
    load(InstructionDeclaration, path)


def test_implicit_operands_are_one_record() -> None:
    vsave = load(InstructionDeclaration, VECTOR / "instructions/VSAVE/instruction.yaml").implicit
    assert (vsave["memory"].kind, vsave["memory"].access) == ("memory", "write")
    assert vsave["vector_modified"].kind == "register"


def test_rejects_an_fp_key() -> None:
    form = {"opcode_space": "isa/opcode_space#SHORT", "encoding": "0", "syntax": "NOP"}
    with pytest.raises(ValidationError):
        InstructionDeclaration.model_validate(
            {"title": "t", "description": "d", "forms": [form], "fflags": {"write": {"OF": "accrued"}}}
        )


@pytest.mark.parametrize(
    "path",
    [
        ("forms", 0, "fixed", 0, "base"),
        ("forms", 1, "fixed", 1, "index"),
        ("forms", 5, "fixed", 0, "displacement"),
        ("forms", 0, "fixed", 0, "stride"),
    ],
)
def test_rejects_a_name_that_is_not_an_operand(path: tuple[str | int, ...]) -> None:
    data = replaced(read_mapping(VECTOR / "instructions/VGATHER/instruction.yaml"), path, "nope")
    with pytest.raises(ValidationError, match="not an operand of the instruction: 'nope'") as caught:
        validate(InstructionDeclaration, data)
    assert [error["loc"] for error in caught.value.errors()] == [path]
