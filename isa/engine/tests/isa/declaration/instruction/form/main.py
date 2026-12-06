import pytest
from pydantic import ValidationError

from bedrock.declaration.main import load
from bedrock.declaration.range import InclusiveRangeDeclaration
from bedrock.declaration.reference import SpecificationReferenceDeclaration
from bedrock.isa.declaration.instruction.form.field.immediate import InstructionFormImmediateFieldDeclaration
from bedrock.isa.declaration.instruction.form.field.register import InstructionFormRegisterFieldDeclaration
from bedrock.isa.declaration.instruction.form.field.register_pair import (
    InstructionFormRegisterPairFieldDeclaration,
)
from bedrock.isa.declaration.instruction.form.field.size import InstructionFormSizeFieldDeclaration
from bedrock.isa.declaration.instruction.form.field.table import InstructionFormTableFieldDeclaration
from bedrock.isa.declaration.instruction.form.fixed.next_instruction import (
    InstructionFormNextInstructionFixedOperandDeclaration,
)
from bedrock.isa.declaration.instruction.form.fixed.register import InstructionFormRegisterFixedOperandDeclaration
from bedrock.isa.declaration.instruction.form.fixed.size import InstructionFormSizeFixedOperandDeclaration
from bedrock.isa.declaration.instruction.form.fixed.value import InstructionFormValueFixedOperandDeclaration
from bedrock.isa.declaration.instruction.form.main import InstructionFormDeclaration
from bedrock.isa.declaration.instruction.form.payload.control_register import (
    InstructionFormControlRegisterPayloadOperandDeclaration,
)
from bedrock.isa.declaration.instruction.form.payload.cpuid_index import (
    InstructionFormCpuidIndexPayloadOperandDeclaration,
)
from bedrock.isa.declaration.instruction.form.payload.immediate import (
    InstructionFormImmediatePayloadOperandDeclaration,
)
from bedrock.isa.declaration.instruction.form.payload.relative_target import (
    InstructionFormRelativeTargetPayloadOperandDeclaration,
)
from bedrock.isa.declaration.instruction.main import InstructionDeclaration
from tests.specification import ISA


def _forms(path: str) -> list[InstructionFormDeclaration]:
    return list(load(InstructionDeclaration, ISA / path / "instruction.yaml").forms)


def _form(**keys: object) -> dict[str, object]:
    return {"opcode_space": "isa/opcode_space#SHORT", "encoding": "0", "syntax": "NOP", **keys}


def _ref(text: str) -> SpecificationReferenceDeclaration:
    return SpecificationReferenceDeclaration.model_validate(text)


def test_an_operand_is_a_field_in_one_form_and_fixed_in_another() -> None:
    extrashort, short = _forms("instructions/ADD")[:2]
    size, src, dst = extrashort.fixed
    assert isinstance(size, InstructionFormSizeFixedOperandDeclaration) and size.size == _ref("isa/size#Q")
    assert isinstance(src, InstructionFormValueFixedOperandDeclaration) and src.value == 8
    assert isinstance(dst, InstructionFormRegisterFixedOperandDeclaration) and dst.width == "size"
    assert [(field.operand, field.letter) for field in short.fields] == [("size", "z"), ("src", "s"), ("dst", "d")]
    assert isinstance(short.fields[0], InstructionFormSizeFieldDeclaration)


def test_width_is_an_operand_name_or_a_size() -> None:
    (field,) = _forms("instructions/PUSHP")[0].fields
    assert isinstance(field, InstructionFormRegisterPairFieldDeclaration)
    assert field.width == _ref("isa/size#Q")
    register = _forms("instructions/ADD")[1].fields[1]
    assert isinstance(register, InstructionFormRegisterFieldDeclaration) and register.width == "size"


def test_size_allowed_names_a_range_of_the_table() -> None:
    size = next(
        field
        for form in _forms("instructions/CALLcc")
        for field in form.fields
        if isinstance(field, InstructionFormTableFieldDeclaration | InstructionFormSizeFieldDeclaration)
        and field.allowed is not None
    )
    assert size.allowed is not None and size.allowed.ranges == frozenset(
        (InclusiveRangeDeclaration[str](start="EQ", end="GT"),)
    )


def test_immediate_allowed_is_a_set_of_integers() -> None:
    field = _forms("instructions/PTQUERY")[0].fields[0]
    assert isinstance(field, InstructionFormImmediateFieldDeclaration)
    assert field.value == "enumeration"
    assert field.allowed is not None and field.allowed.ranges == frozenset(
        (InclusiveRangeDeclaration[int](start=1, end=4),)
    )


def test_table_excludes_an_entry() -> None:
    form = _forms("instructions/REPcc")[0]
    (table,) = [field for field in form.fields if isinstance(field, InstructionFormTableFieldDeclaration)]
    assert table.excluded == ["F"]
    assert any(isinstance(fixed, InstructionFormNextInstructionFixedOperandDeclaration) for fixed in form.fixed)


@pytest.mark.parametrize(
    ("path", "kind"),
    [
        ("instructions/RDPMC", InstructionFormCpuidIndexPayloadOperandDeclaration),
        ("instructions/RDCR", InstructionFormControlRegisterPayloadOperandDeclaration),
        ("instructions/CALL", InstructionFormRelativeTargetPayloadOperandDeclaration),
        ("instructions/ADD", InstructionFormImmediatePayloadOperandDeclaration),
    ],
)
def test_payload_kinds(path: str, kind: type[object]) -> None:
    assert any(isinstance(payload, kind) for form in _forms(path) for payload in form.payload)


def test_a_tbd_form_has_no_encoding() -> None:
    form = InstructionFormDeclaration.model_validate({**_form(tbd=True), "encoding": None})
    assert form.tbd and form.encoding is None


@pytest.mark.parametrize("keys", [{"tbd": True}, {"encoding": None}])
def test_encoding_exactly_when_not_tbd(keys: dict[str, object]) -> None:
    with pytest.raises(ValidationError, match="exactly when"):
        InstructionFormDeclaration.model_validate(_form(**keys))


_EXTENSION_KINDS: list[dict[str, object]] = [
    {"payload": [{"operand": "c", "kind": "float_constant", "bytes": 1, "values": []}]},
    {"payload": [{"operand": "d", "kind": "displacement", "bytes": 1, "signed": True}]},
    {"fixed": [{"operand": "a", "kind": "address", "width": "isa/size#Q", "base": "b"}]},
]


@pytest.mark.parametrize("keys", _EXTENSION_KINDS, ids=["fp_payload", "vector_payload", "vector_fixed"])
def test_rejects_an_extension_kind(keys: dict[str, object]) -> None:
    with pytest.raises(ValidationError):
        InstructionFormDeclaration.model_validate(_form(**keys))


def test_syntax_places_only_names() -> None:
    with pytest.raises(ValidationError):
        InstructionFormDeclaration.model_validate(_form(syntax="NOP {0}"))


def test_overlaps_and_sums() -> None:
    bfexts = _forms("instructions/BFEXTS")
    (total,) = [total for form in bfexts for total in form.sums]
    assert (list(total.operands), total.below) == (["lsb", "width"], "size")
    divmods = _forms("instructions/DIVMODS")
    assert any(overlap.operands for form in divmods for overlap in form.overlaps)
