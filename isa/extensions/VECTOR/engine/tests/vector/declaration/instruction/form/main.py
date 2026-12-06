import pytest
from pydantic import ValidationError

from bedrock.declaration.main import load
from bedrock.isa.declaration.instruction.form.payload.relative_target import (
    InstructionFormRelativeTargetPayloadOperandDeclaration,
)
from bedrock.vector.declaration.instruction.form.fixed.address import InstructionFormAddressFixedOperandDeclaration
from bedrock.vector.declaration.instruction.form.main import InstructionFormDeclaration
from bedrock.vector.declaration.instruction.form.payload.displacement import (
    InstructionFormDisplacementPayloadOperandDeclaration,
)
from bedrock.vector.declaration.instruction.main import InstructionDeclaration
from tests.specification import ISA

VECTOR = ISA / "extensions/VECTOR"


def _forms(name: str) -> list[InstructionFormDeclaration]:
    return list(load(InstructionDeclaration, VECTOR / f"instructions/{name}/instruction.yaml").forms)


def test_fixed_address_names_its_terms() -> None:
    addresses = [
        fixed
        for form in _forms("VGATHER")
        for fixed in form.fixed
        if isinstance(fixed, InstructionFormAddressFixedOperandDeclaration)
    ]
    assert {(address.base, address.index, address.scaled) for address in addresses} >= {
        ("base", None, False),
        ("base", "index", True),
    }


@pytest.mark.parametrize(
    ("name", "kind"),
    [
        ("VGATHER", InstructionFormDisplacementPayloadOperandDeclaration),
        ("BPALL", InstructionFormRelativeTargetPayloadOperandDeclaration),
    ],
)
def test_payload_kinds(name: str, kind: type[object]) -> None:
    assert any(isinstance(payload, kind) for form in _forms(name) for payload in form.payload)


def test_a_tbd_form_has_no_encoding() -> None:
    tbd = _forms("VABS")[0]
    assert tbd.tbd and tbd.encoding is None and tbd.fields


def test_overlaps() -> None:
    assert any(overlap.operands for form in _forms("VGATHER") for overlap in form.overlaps)


def test_rejects_an_fp_payload() -> None:
    payload: dict[str, object] = {"operand": "c", "kind": "float_constant", "bytes": 1, "values": []}
    with pytest.raises(ValidationError):
        InstructionFormDeclaration.model_validate(
            {"opcode_space": "isa/opcode_space#SHORT", "encoding": "0", "syntax": "NOP", "payload": [payload]}
        )
