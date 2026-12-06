from copy import deepcopy
from pathlib import Path
from typing import cast

import pytest
from pydantic import ValidationError

from bedrock.declaration.main import load, validate
from bedrock.declaration.reference import SpecificationReferenceDeclaration
from bedrock.declaration.tagged_reference import TaggedSpecificationReference
from bedrock.isa.declaration.instruction.flags.condition import InstructionFlagsConditionDeclaration
from bedrock.isa.declaration.instruction.main import InstructionDeclaration
from tests.specification import ISA, read_mapping, replaced

# FP, FPTRANSA, VECTOR and VECTORFP add instruction keys or words, so they read their instructions with their own types.
FILES = sorted(
    path
    for path in ISA.glob("**/instructions/*/instruction.yaml")
    if not {"FP", "FPTRANSA", "VECTORFP", "VECTOR"} & set(path.relative_to(ISA).parts)
)


def _load(path: str) -> InstructionDeclaration:
    return load(InstructionDeclaration, ISA / path)


def _minimal(**keys: object) -> dict[str, object]:
    form = {"opcode_space": TaggedSpecificationReference("isa/opcode_space#SHORT"), "encoding": "0", "syntax": "NOP"}
    return {"title": "t", "description": "d", "forms": [form], **keys}


def test_instructions_of_the_modules_without_their_own_type() -> None:
    assert len(FILES) == 176


@pytest.mark.parametrize("path", FILES, ids=lambda path: str(path.parent.relative_to(ISA)))
def test_every_instruction_reads(path: Path) -> None:
    load(InstructionDeclaration, path.parent)


def test_operands_are_described_at_the_root() -> None:
    add = _load("instructions/ADD")
    assert list(add.operands) == ["size", "src", "dst"]
    assert len(add.forms) == 11
    assert (add.repeat, add.repcc_observes) == ("repcc", "dst")


def test_repcc_observes_keeps_the_reserved_word() -> None:
    assert _load("instructions/TEST").repcc_observes == "computed"


def test_flags_read_the_condition_operand() -> None:
    flags = _load("instructions/Jcc").flags
    assert flags is not None and flags.read == InstructionFlagsConditionDeclaration(condition="cc")


def test_flags_take_only_the_integer_words() -> None:
    with pytest.raises(ValidationError):
        InstructionDeclaration.model_validate(_minimal(flags={"write": {"C": "accrued"}}))


def test_alias_fixes_an_operand() -> None:
    (alias,) = _load("instructions/REPcc").aliases
    assert (alias.name, alias.operand, alias.value) == ("REP", "cc", "T")


def test_implicit_operands_are_one_record() -> None:
    memory = _load("instructions/SAVE").implicit["memory"]
    assert (memory.kind, memory.access, memory.register_) == ("memory", "write", None)
    assert any(
        implicit.kind == "register" and implicit.register_ is not None
        for path in FILES
        for implicit in load(InstructionDeclaration, path.parent).implicit.values()
    )
    assert any(implicit.kind == "stack" for implicit in _load("extensions/CFI/instructions/PRET").implicit.values())


def test_required_cpuid_is_a_reference() -> None:
    assert _load("instructions/MADD").required_cpuid == SpecificationReferenceDeclaration.model_validate(
        TaggedSpecificationReference("isa/cpuid/BASE/INSTRUCTIONS/FEATURES#MADDSUB")
    )


@pytest.mark.parametrize(
    "keys",
    [{"fflags": {"write": {"OF": "accrued"}}}, {"accuracy_contract": {}}],
    ids=["fp", "fptransa"],
)
def test_rejects_an_extension_key(keys: dict[str, object]) -> None:
    with pytest.raises(ValidationError):
        InstructionDeclaration.model_validate(_minimal(**keys))


def test_needs_forms() -> None:
    with pytest.raises(ValidationError):
        InstructionDeclaration.model_validate({"title": "t", "description": "d"})


def _read(path: str) -> dict[str, object]:
    return read_mapping(ISA / path / "instruction.yaml")


@pytest.mark.parametrize(
    ("instruction", "path", "loc"),
    [
        ("instructions/ADD", ("repcc_observes",), ("repcc_observes", "name")),
        ("instructions/CALLcc", ("flags", "read", "condition"), ("flags", "read", "condition", "condition")),
        ("instructions/REPcc", ("aliases", 0, "operand"), ("aliases", 0, "operand")),
    ],
)
def test_rejects_a_name_that_is_not_an_operand(
    instruction: str, path: tuple[str | int, ...], loc: tuple[str | int, ...]
) -> None:
    with pytest.raises(ValidationError, match="not an operand of the instruction: 'nope'") as caught:
        validate(InstructionDeclaration, replaced(_read(instruction), path, "nope"))
    assert [error["loc"] for error in caught.value.errors()] == [loc]


def test_repcc_observes_reads_the_reserved_word_before_a_name() -> None:
    validate(InstructionDeclaration, replaced(_read("instructions/ADD"), ("repcc_observes",), "computed"))


def test_rejects_an_unused_operand() -> None:
    add = _read("instructions/ADD")
    data = replaced(add, ("operands",), {**cast(dict[str, object], add["operands"]), "extra": "e"})
    with pytest.raises(ValidationError, match=r"operands that no place names: \['extra'\]") as caught:
        validate(InstructionDeclaration, data)
    assert [error["loc"] for error in caught.value.errors()] == [()]


def test_checks_skip_without_a_context() -> None:
    data = replaced(_read("instructions/ADD"), ("forms", 1, "fields", 0, "operand"), "nope")
    InstructionDeclaration.model_validate(data)


def test_each_root_replaces_the_scope_of_a_shared_context() -> None:
    context: dict[str, object] = {}
    InstructionDeclaration.model_validate(_read("instructions/ADD"), context=context)
    InstructionDeclaration.model_validate(_read("instructions/REPcc"), context=context)


@pytest.mark.parametrize("operands", [["size"], "size", None])
def test_operands_not_a_mapping_is_the_one_error(operands: object) -> None:
    with pytest.raises(ValidationError) as caught:
        validate(InstructionDeclaration, replaced(_read("instructions/ADD"), ("operands",), operands))
    assert [error["loc"] for error in caught.value.errors()] == [("operands",)]


def test_operands_not_a_mapping_closes_an_earlier_scope() -> None:
    context: dict[str, object] = {}
    InstructionDeclaration.model_validate(_read("instructions/ADD"), context=context)
    with pytest.raises(ValidationError) as caught:
        InstructionDeclaration.model_validate(
            replaced(_read("instructions/REPcc"), ("operands",), ["cc"]), context=context
        )
    assert [error["loc"] for error in caught.value.errors()] == [("operands",)]


@pytest.mark.parametrize("data", [["ADD"], "ADD", {"title": "t", "description": "d"}])
def test_a_root_that_is_not_an_instruction_is_a_validation_error(data: object) -> None:
    with pytest.raises(ValidationError):
        validate(InstructionDeclaration, data)


def test_rejects_computed_as_an_operand_name() -> None:
    add = _read("instructions/ADD")
    data = replaced(add, ("operands",), {**cast(dict[str, object], add["operands"]), "computed": "c"})
    with pytest.raises(ValidationError, match=r"`computed` is a reserved word, not an operand name") as caught:
        validate(InstructionDeclaration, data)
    assert caught.value.errors()[0]["loc"][-3:] == ("operands", "computed", "[key]")


def test_rejects_computed_as_an_operand_name_when_repcc_observes_the_word() -> None:
    cmp = _read("instructions/CMP")
    assert cmp["repcc_observes"] == "computed"
    data = replaced(cmp, ("operands",), {**cast(dict[str, object], cmp["operands"]), "computed": "c"})
    with pytest.raises(ValidationError, match=r"`computed` is a reserved word, not an operand name") as caught:
        validate(InstructionDeclaration, data)
    assert "that no place names" not in str(caught.value)


def test_rejects_an_alias_of_a_non_table_operand() -> None:
    data = replaced(_read("instructions/REPcc"), ("aliases", 0, "operand"), "counter")
    with pytest.raises(ValidationError, match=r"alias 'REP' sets 'counter', which is not a table field in form 0"):
        validate(InstructionDeclaration, data)


def test_an_alias_is_checked_in_every_form() -> None:
    repcc = _read("instructions/REPcc")
    forms = cast(list[dict[str, object]], repcc["forms"])
    two = replaced(repcc, ("forms",), [forms[0], deepcopy(forms[0])])
    validate(InstructionDeclaration, two)
    broken = replaced(two, ("forms", 1, "fields", 0, "kind"), "immediate")
    with pytest.raises(ValidationError, match=r"alias 'REP' sets 'cc', which is not a table field in form 1"):
        validate(InstructionDeclaration, broken)
