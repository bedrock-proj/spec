import pytest
from pydantic import ValidationError

from bedrock.declaration.main import load, validate
from bedrock.declaration.range import InclusiveRangeDeclaration
from bedrock.declaration.reference import SpecificationReferenceDeclaration
from bedrock.declaration.tagged_reference import TaggedSpecificationReference
from bedrock.isa.declaration.instruction.form.field import InstructionFormFieldDeclaration
from bedrock.isa.declaration.instruction.form.main import InstructionFormDeclaration
from bedrock.isa.declaration.instruction.main import InstructionDeclaration
from tests.specification import ISA, read_mapping, replaced


def _forms(path: str) -> list[InstructionFormDeclaration]:
    return list(load(InstructionDeclaration, ISA / path).forms)


def _form(**keys: object) -> dict[str, object]:
    return {
        "opcode_space": TaggedSpecificationReference("isa/opcode_space#SHORT"),
        "encoding": "0",
        "syntax": "NOP",
        **keys,
    }


def _ref(text: str) -> SpecificationReferenceDeclaration:
    return SpecificationReferenceDeclaration.model_validate(TaggedSpecificationReference(text))


def test_an_operand_is_a_field_in_one_form_and_fixed_in_another() -> None:
    extrashort, short = _forms("instructions/ADD")[:2]
    size, src, dst = extrashort.fixed
    assert (size.kind, size.size) == ("size", _ref("isa/size#Q"))
    assert (src.kind, src.value, src.register_) == ("value", 8, None)
    assert (dst.kind, dst.width) == ("register", "size")
    assert [(field.operand, field.letter) for field in short.fields] == [("size", "z"), ("src", "s"), ("dst", "d")]
    assert short.fields[0].kind == "size"


def test_width_is_an_operand_name_or_a_size() -> None:
    (field,) = _forms("instructions/PUSHP")[0].fields
    assert (field.kind, field.width) == ("register_pair", _ref("isa/size#Q"))
    register = _forms("instructions/ADD")[1].fields[1]
    assert (register.kind, register.width) == ("register", "size")


def test_size_allowed_names_a_range_of_the_table() -> None:
    allowed = next(
        field.allowed
        for form in _forms("instructions/CALLcc")
        for field in form.fields
        if field.kind in {"size", "table"} and field.allowed is not None
    )
    assert allowed.ranges == frozenset((InclusiveRangeDeclaration[str](start="EQ", end="GT"),))


def test_immediate_allowed_is_a_set_of_integers() -> None:
    field = _forms("instructions/PTQUERY")[0].fields[0]
    assert (field.kind, field.value) == ("immediate", "enumeration")
    assert field.allowed is not None and field.allowed.ranges == frozenset(
        (InclusiveRangeDeclaration[int](start=1, end=4),)
    )


def test_table_excludes_an_entry() -> None:
    form = _forms("instructions/REPcc")[0]
    (table,) = [field for field in form.fields if field.kind == "table"]
    assert table.excluded == ["F"]
    assert any(fixed.kind == "next_instruction" for fixed in form.fixed)


def test_excluded_reads_references_before_names() -> None:
    excluded = next(field.excluded for form in _forms("instructions/MOV") for field in form.fields if field.excluded)
    assert all(isinstance(entry, SpecificationReferenceDeclaration) for entry in excluded)


@pytest.mark.parametrize(
    ("path", "kind"),
    [
        ("instructions/RDPMC", "cpuid_index"),
        ("instructions/RDCR", "control_register"),
        ("instructions/CALL", "relative_target"),
        ("instructions/ADD", "immediate"),
    ],
)
def test_payload_kinds(path: str, kind: str) -> None:
    assert any(payload.kind == kind for form in _forms(path) for payload in form.payload)


def test_a_tbd_form_has_no_encoding() -> None:
    form = InstructionFormDeclaration.model_validate({**_form(tbd=True), "encoding": None})
    assert form.tbd and form.encoding is None


@pytest.mark.parametrize("keys", [{"tbd": True}, {"encoding": None}])
def test_encoding_exactly_when_not_tbd(keys: dict[str, object]) -> None:
    with pytest.raises(ValidationError, match="exactly when"):
        InstructionFormDeclaration.model_validate(_form(**keys))


_EXTENSION_WORDS_AND_KEYS: list[dict[str, object]] = [
    {"payload": [{"operand": "c", "kind": "float_constant", "bytes": 1}]},
    {"payload": [{"operand": "c", "kind": "immediate", "bytes": 1, "values": []}]},
    {"payload": [{"operand": "d", "kind": "displacement", "bytes": 1, "signed": True}]},
    {"fixed": [{"operand": "a", "kind": "address"}]},
    {"fixed": [{"operand": "a", "kind": "register", "base": "b"}]},
]


@pytest.mark.parametrize(
    "keys",
    _EXTENSION_WORDS_AND_KEYS,
    ids=["fp_payload_word", "fp_payload_key", "vector_payload_word", "vector_fixed_word", "vector_fixed_key"],
)
def test_rejects_an_extension_word_or_key(keys: dict[str, object]) -> None:
    with pytest.raises(ValidationError):
        InstructionFormDeclaration.model_validate(_form(**keys))


def test_syntax_places_only_names() -> None:
    with pytest.raises(ValidationError):
        InstructionFormDeclaration.model_validate(_form(syntax="NOP {0}"))


def test_overlaps_and_sums_are_one_record() -> None:
    bfexts = _forms("instructions/BFEXTS")
    (total,) = [total for form in bfexts for total in form.sums]
    assert (list(total.operands), total.below) == (["lsb", "width"], "size")
    divmods = _forms("instructions/DIVMODS")
    assert any(overlap.operands and overlap.below is None for form in divmods for overlap in form.overlaps)


@pytest.mark.parametrize(
    ("path", "value", "loc"),
    [
        (("forms", 1, "fields", 0, "operand"), "nope", ("forms", 1, "fields", 0, "operand")),
        (("forms", 1, "fields", 1, "width"), "nope", ("forms", 1, "fields", 1, "width", "name")),
        (("forms", 0, "fixed", 1, "operand"), "nope", ("forms", 0, "fixed", 1, "operand")),
        (("forms", 0, "fixed", 2, "width"), "nope", ("forms", 0, "fixed", 2, "width")),
        (("forms", 3, "payload", 0, "operand"), "nope", ("forms", 3, "payload", 0, "operand")),
        (("forms", 3, "payload", 0, "width"), "nope", ("forms", 3, "payload", 0, "width")),
        (("forms", 1, "syntax"), "ADD.{nope} {src}, {dst}", ("forms", 1, "syntax")),
    ],
)
def test_rejects_a_name_that_is_not_an_operand(
    path: tuple[str | int, ...], value: str, loc: tuple[str | int, ...]
) -> None:
    data = replaced(read_mapping(ISA / "instructions/ADD/instruction.yaml"), path, value)
    with pytest.raises(ValidationError, match="not an operand of the instruction: 'nope'") as caught:
        validate(InstructionDeclaration, data)
    assert [error["loc"] for error in caught.value.errors()] == [loc]


def test_a_tagged_width_is_a_reference() -> None:
    path = ("forms", 1, "fields", 1, "width")
    data = replaced(
        read_mapping(ISA / "instructions/ADD/instruction.yaml"), path, TaggedSpecificationReference("isa/size#Q#")
    )
    with pytest.raises(ValidationError, match="not a reference") as caught:
        validate(InstructionDeclaration, data)
    assert [error["loc"] for error in caught.value.errors()] == [(*path, "reference")]


@pytest.mark.parametrize(
    ("instruction", "path"),
    [
        ("DIVMODS", ("forms", 0, "overlaps", 0, "operands", 1)),
        ("BFEXTS", ("forms", 0, "sums", 0, "operands", 0)),
        ("BFEXTS", ("forms", 0, "sums", 0, "below")),
    ],
)
def test_a_relation_names_operands(instruction: str, path: tuple[str | int, ...]) -> None:
    data = replaced(read_mapping(ISA / "instructions" / instruction / "instruction.yaml"), path, "nope")
    with pytest.raises(ValidationError, match="not an operand of the instruction: 'nope'") as caught:
        validate(InstructionDeclaration, data)
    assert [error["loc"] for error in caught.value.errors()] == [path]


def _add() -> dict[str, object]:
    return read_mapping(ISA / "instructions/ADD/instruction.yaml")


def test_rejects_an_operand_twice_in_a_form() -> None:
    data = replaced(_add(), ("forms", 0, "fixed", 1, "operand"), "size")
    with pytest.raises(ValidationError, match=r"operands written twice in a form: \['size'\]"):
        validate(InstructionDeclaration, data)


def test_rejects_a_letter_twice_in_a_form() -> None:
    data = replaced(_add(), ("forms", 1, "fields", 1, "letter"), "z")
    with pytest.raises(ValidationError, match=r"field letters written twice in a form: \['z'\]"):
        validate(InstructionDeclaration, data)


def test_rejects_an_encoding_letter_without_a_field() -> None:
    data = replaced(_add(), ("forms", 1, "encoding"), "00001zssssdddx")
    with pytest.raises(ValidationError, match=r"encoding letters with no field: \['x'\]"):
        validate(InstructionDeclaration, data)


def test_rejects_a_field_letter_not_in_the_encoding() -> None:
    data = replaced(_add(), ("forms", 1, "encoding"), "00001zssss0000")
    with pytest.raises(ValidationError, match=r"field letters not in the encoding: \['d'\]"):
        validate(InstructionDeclaration, data)


def test_tbd_form_skips_the_letter_match() -> None:
    field = {"operand": "x", "letter": "a", "kind": "immediate"}
    form = _form(tbd=True, fields=[field])
    del form["encoding"]
    validate(InstructionFormDeclaration, form)


def test_tbd_form_still_rejects_a_repeated_letter() -> None:
    fields = [
        {"operand": "x", "letter": "a", "kind": "immediate"},
        {"operand": "y", "letter": "a", "kind": "immediate"},
    ]
    form = _form(tbd=True, fields=fields)
    del form["encoding"]
    with pytest.raises(ValidationError, match=r"field letters written twice in a form: \['a'\]"):
        validate(InstructionFormDeclaration, form)


def test_a_tagged_width_without_a_slash_is_a_reference() -> None:
    path = ("forms", 1, "fields", 1, "width")
    data = replaced(
        read_mapping(ISA / "instructions/ADD/instruction.yaml"), path, TaggedSpecificationReference("isa#Q")
    )
    width = validate(InstructionDeclaration, data).forms[1].fields[1].width
    assert width == _ref("isa#Q")


_FIELD = {"operand": "dst", "letter": "d", "kind": "register"}


@pytest.mark.parametrize(("key", "value"), [("width", "isa/size#Q"), ("excluded", ["isa/ea/EA/IMM"])])
def test_an_untagged_reference_is_not_a_name(key: str, value: object) -> None:
    # No instruction root, so no operand scope: the name grammar alone rejects it.
    with pytest.raises(ValidationError, match="String should match pattern"):
        InstructionFormFieldDeclaration.model_validate({**_FIELD, key: value})
