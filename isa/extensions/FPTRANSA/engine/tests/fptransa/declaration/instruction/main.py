from pathlib import Path

import pytest
from pydantic import ValidationError

from bedrock.declaration.main import load, validate
from bedrock.fptransa.declaration.instruction.accuracy_contract.property import (
    InstructionAccuracyContractPropertyDeclaration,
)
from bedrock.fptransa.declaration.instruction.main import InstructionDeclaration
from tests.specification import ISA, read_mapping, replaced

FPTRANSA = ISA / "extensions/FPTRANSA"
FILES = sorted(FPTRANSA.glob("instructions/*/instruction.yaml"))


def test_instructions_of_fptransa() -> None:
    assert len(FILES) == 19


@pytest.mark.parametrize("path", FILES, ids=lambda path: path.parent.name)
def test_every_instruction_reads(path: Path) -> None:
    load(InstructionDeclaration, path)


def test_contract_of_fetoxa() -> None:
    fetoxa = load(InstructionDeclaration, FPTRANSA / "instructions/FETOXA/instruction.yaml")
    contract = fetoxa.accuracy_contract
    assert (contract.contract_id, contract.notation) == (12, "e^{{x}}")
    assert [(anchor.source, anchor.result) for anchor in contract.anchors][2] == (r"+\infty", r"+\infty")
    monotonic, value_range = contract.properties
    assert (monotonic.monotonic, monotonic.over) == ("nondecreasing", None)
    assert value_range.range == r"[0, +\infty)"
    assert fetoxa.fflags is not None


def test_two_results_give_two_notations_and_anchor_results() -> None:
    contract = load(InstructionDeclaration, FPTRANSA / "instructions/FSINCOSA/instruction.yaml").accuracy_contract
    assert contract.notation == [r"\sin({x})", r"\cos({x})"]
    assert contract.anchors[0].result == ["+0", "+1"]


@pytest.mark.parametrize("value", [{"symmetry": "even?"}, {"monotonic": "up"}, {"range": "$x$"}, {"bound": "[0, 1]"}])
def test_a_property_takes_the_inventory_keys_and_words(value: dict[str, str]) -> None:
    with pytest.raises(ValidationError):
        InstructionAccuracyContractPropertyDeclaration.model_validate(value)


def test_needs_an_accuracy_contract() -> None:
    form = {"opcode_space": "isa/opcode_space#SHORT", "encoding": "0", "syntax": "NOP"}
    with pytest.raises(ValidationError):
        InstructionDeclaration.model_validate({"title": "t", "description": "d", "forms": [form]})


def test_rejects_a_name_that_is_not_an_operand() -> None:
    path: tuple[str | int, ...] = ("forms", 0, "fields", 1, "operand")
    data = replaced(read_mapping(FPTRANSA / "instructions/FETOXA/instruction.yaml"), path, "nope")
    with pytest.raises(ValidationError, match="not an operand of the instruction: 'nope'") as caught:
        validate(InstructionDeclaration, data)
    assert [error["loc"] for error in caught.value.errors()] == [path]
