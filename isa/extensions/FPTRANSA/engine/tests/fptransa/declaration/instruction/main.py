from pathlib import Path

import pytest
from pydantic import TypeAdapter, ValidationError

from bedrock.declaration.main import load
from bedrock.fptransa.declaration.instruction.accuracy_contract.property.main import (
    AccuracyContractPropertyDeclaration,
)
from bedrock.fptransa.declaration.instruction.accuracy_contract.property.monotonic import (
    AccuracyContractMonotonicPropertyDeclaration,
)
from bedrock.fptransa.declaration.instruction.accuracy_contract.property.range import (
    AccuracyContractRangePropertyDeclaration,
)
from bedrock.fptransa.declaration.instruction.main import InstructionDeclaration
from tests.specification import ISA

FPTRANSA = ISA / "extensions/FPTRANSA"
FILES = sorted(FPTRANSA.glob("instructions/*/instruction.yaml"))
PROPERTY = TypeAdapter[AccuracyContractPropertyDeclaration](AccuracyContractPropertyDeclaration)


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
    assert isinstance(monotonic, AccuracyContractMonotonicPropertyDeclaration) and monotonic.over is None
    assert isinstance(value_range, AccuracyContractRangePropertyDeclaration) and value_range.range == r"[0, +\infty)"
    assert fetoxa.fflags is not None


def test_two_results_give_two_notations_and_anchor_results() -> None:
    contract = load(InstructionDeclaration, FPTRANSA / "instructions/FSINCOSA/instruction.yaml").accuracy_contract
    assert contract.notation == [r"\sin({x})", r"\cos({x})"]
    assert contract.anchors[0].result == ["+0", "+1"]


@pytest.mark.parametrize("value", [{"symmetry": "odd", "range": "[0, 1]"}, {"over": "[0, 1]"}, {"symmetry": "even?"}])
def test_a_property_writes_one_known_key(value: dict[str, str]) -> None:
    with pytest.raises(ValidationError):
        PROPERTY.validate_python(value)
