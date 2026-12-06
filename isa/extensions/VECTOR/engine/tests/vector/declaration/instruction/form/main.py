import pytest
from pydantic import ValidationError

from bedrock.declaration.main import load
from bedrock.vector.declaration.instruction.form.main import InstructionFormDeclaration
from bedrock.vector.declaration.instruction.main import InstructionDeclaration
from tests.specification import ISA

VECTOR = ISA / "extensions/VECTOR"


def _forms(name: str) -> list[InstructionFormDeclaration]:
    return list(load(InstructionDeclaration, VECTOR / f"instructions/{name}/instruction.yaml").forms)


def test_fixed_address_names_its_terms() -> None:
    addresses = [fixed for form in _forms("VGATHER") for fixed in form.fixed if fixed.kind == "address"]
    assert {(address.base, address.index, address.scaled) for address in addresses} >= {
        ("base", None, False),
        ("base", "index", True),
    }


@pytest.mark.parametrize(("name", "kind"), [("VGATHER", "displacement"), ("BPALL", "relative_target")])
def test_payload_kinds(name: str, kind: str) -> None:
    assert any(payload.kind == kind for form in _forms(name) for payload in form.payload)


def test_a_tbd_form_has_no_encoding() -> None:
    tbd = _forms("VABS")[0]
    assert tbd.tbd and tbd.encoding is None and tbd.fields


def test_overlaps() -> None:
    assert any(overlap.operands for form in _forms("VGATHER") for overlap in form.overlaps)


@pytest.mark.parametrize(
    "payload",
    [
        {"operand": "c", "kind": "float_constant", "bytes": 1},
        {"operand": "c", "kind": "immediate", "bytes": 1, "values": []},
    ],
    ids=["fp_word", "fp_key"],
)
def test_rejects_an_fp_payload(payload: dict[str, object]) -> None:
    with pytest.raises(ValidationError):
        InstructionFormDeclaration.model_validate(
            {"opcode_space": "isa/opcode_space#SHORT", "encoding": "0", "syntax": "NOP", "payload": [payload]}
        )
