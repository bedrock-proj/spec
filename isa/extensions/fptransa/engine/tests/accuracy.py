"""Unit tests for FPTRANSA `AccuracyContractMixin` and schema validation (D5, D8, U-106)."""

from __future__ import annotations

from pathlib import Path as FsPath

import pytest
from pydantic import ValidationError

from bedrock.declaration.error import LoadError
from bedrock.declaration.path import Path
from bedrock.fptransa import accuracy
from bedrock.fptransa.accuracy import (
    RESULT,
    AccuracyContract,
    AccuracyContractMixin,
    Anchor,
    Interval,
    Monotonic,
    Range,
    Symmetry,
    check_accuracy_contracts,
)
from bedrock.instruction import Instruction
from bedrock.specification import load_isa

SPEC_ROOT = FsPath(__file__).resolve().parents[5]


def test_accuracy_contracts_from_real_isa() -> None:
    assert not hasattr(accuracy, "value_tex")
    assert [fld.name for fld in RESULT] == ["PRESENT", "D_MAX_ULP_Q8_8", "S_MAX_ULP_Q8_8"]

    isa = load_isa(SPEC_ROOT, include_extensions=True)
    fsinha = isa.require(Path.parse("isa/extensions/FPTRANSA/instructions/FSINHA"), Instruction)
    assert isinstance(fsinha, AccuracyContractMixin) and fsinha.accuracy_contract is not None
    contract = fsinha.accuracy_contract
    assert contract.contract_id == 8
    assert isinstance(contract.properties[0], Symmetry)
    assert isinstance(contract.properties[1], Monotonic)

    iv = Interval.parse("[-1, +1)")
    assert (iv.low, iv.high, iv.open_left, iv.open_right) == ("-1", "+1", False, True)
    rng = Range(range="[-1, +1]")
    assert rng.interval().high == "+1"

    check_accuracy_contracts(isa)


def test_accuracy_contract_validation_and_uniqueness() -> None:
    with pytest.raises(ValidationError, match="is not a contract value"):
        Anchor(source="not_a_value", result="+0")

    with pytest.raises(ValidationError, match="needs 2 result"):
        AccuracyContract(
            contract_id=99,
            reference=r"$\sin/\cos$",
            notation=(r"\sin({x})", r"\cos({x})"),
            domain="finite values",
            anchors=(Anchor(source="+0", result="+0"),),
        )

    isa = load_isa(SPEC_ROOT, include_extensions=True)
    fsinha = isa.require(Path.parse("isa/extensions/FPTRANSA/instructions/FSINHA"), Instruction)
    fsincosa = isa.require(Path.parse("isa/extensions/FPTRANSA/instructions/FSINCOSA"), Instruction)
    assert isinstance(fsinha, AccuracyContractMixin) and isinstance(fsincosa, AccuracyContractMixin)
    assert fsinha.accuracy_contract is not None and fsincosa.accuracy_contract is not None
    fsincosa.accuracy_contract = AccuracyContract(
        contract_id=fsinha.accuracy_contract.contract_id,
        reference="dup",
        notation="dup({x})",
        domain="finite",
    )
    with pytest.raises(LoadError, match="duplicate accuracy contract_id"):
        check_accuracy_contracts(isa)
