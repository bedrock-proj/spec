from pathlib import Path

import pytest
from pydantic import ValidationError

from bedrock.declaration.main import load, validate
from bedrock.fp.declaration.instruction.main import InstructionDeclaration
from tests.specification import ISA, read_mapping, replaced

FP = ISA / "extensions/FP"

FILES = sorted(FP.glob("instructions/*/instruction.yaml"))


def _minimal(**keys: object) -> dict[str, object]:
    form = {"opcode_space": "isa/opcode_space#SHORT", "encoding": "0", "syntax": "NOP"}
    return {"title": "t", "description": "d", "forms": [form], **keys}


def test_instructions_of_fp() -> None:
    assert len(FILES) == 50


@pytest.mark.parametrize("path", FILES, ids=lambda path: path.parent.name)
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
    assert payload.kind == "float_constant"
    one = next(value for value in payload.values if value.name == "ONE")
    assert (one.value, one.s, one.d) == (0x02, 0x3F800000, 0x3FF0000000000000)


def test_rejects_an_accuracy_contract() -> None:
    with pytest.raises(ValidationError):
        InstructionDeclaration.model_validate(_minimal(accuracy_contract={}))


@pytest.mark.parametrize(
    "operand",
    [{"operand": "d", "kind": "displacement", "bytes": 1}, {"operand": "a", "kind": "address"}],
    ids=["vector_payload_word", "vector_fixed_word"],
)
def test_rejects_a_vector_word(operand: dict[str, object]) -> None:
    key = "payload" if operand["kind"] == "displacement" else "fixed"
    form = {"opcode_space": "isa/opcode_space#SHORT", "encoding": "0", "syntax": "NOP", key: [operand]}
    with pytest.raises(ValidationError):
        InstructionDeclaration.model_validate({"title": "t", "description": "d", "forms": [form]})


# No FP instruction writes `fflags.read` as a condition; FMOVcc's `flags.read` does, and `fflags` reads the same way.
@pytest.mark.parametrize(
    ("path", "value"),
    [(("flags", "read", "condition"), "nope"), (("fflags", "read"), {"condition": "nope"})],
    ids=["flags", "fflags"],
)
def test_condition_names_an_operand(path: tuple[str, ...], value: object) -> None:
    data = replaced(read_mapping(FP / "instructions/FMOVcc/instruction.yaml"), path, value)
    with pytest.raises(ValidationError, match="not an operand of the instruction: 'nope'") as caught:
        validate(InstructionDeclaration, data)
    assert [error["loc"] for error in caught.value.errors()] == [(path[0], "read", "condition", "condition")]
