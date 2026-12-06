from pathlib import Path
from typing import cast

import pytest
from pydantic import ValidationError

from bedrock.declaration.main import load, validate
from bedrock.declaration.reference import SpecificationReferenceDeclaration
from bedrock.isa.declaration.instruction.flags.condition import InstructionFlagsConditionDeclaration
from bedrock.isa.declaration.instruction.main import InstructionDeclaration
from tests.specification import ISA, error_places, read_mapping, replaced

# FP, FPTRANSA, VECTOR and VECTORFP add instruction keys or words, so they read their instructions with their own types.
FILES = sorted(
    path
    for path in ISA.glob("**/instructions/*/instruction.yaml")
    if not {"FP", "FPTRANSA", "VECTORFP", "VECTOR"} & set(path.relative_to(ISA).parts)
)


def _load(path: str) -> InstructionDeclaration:
    return load(InstructionDeclaration, ISA / path / "instruction.yaml")


def _minimal(**keys: object) -> dict[str, object]:
    form = {"opcode_space": "isa/opcode_space#SHORT", "encoding": "0", "syntax": "NOP"}
    return {"title": "t", "description": "d", "forms": [form], **keys}


def test_instructions_of_the_modules_without_their_own_type() -> None:
    assert len(FILES) == 176


@pytest.mark.parametrize("path", FILES, ids=lambda path: str(path.parent.relative_to(ISA)))
def test_every_instruction_reads(path: Path) -> None:
    load(InstructionDeclaration, path)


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
        for implicit in load(InstructionDeclaration, path).implicit.values()
    )
    assert any(implicit.kind == "stack" for implicit in _load("extensions/CFI/instructions/PRET").implicit.values())


def test_required_cpuid_is_a_reference() -> None:
    assert _load("instructions/MADD").required_cpuid == SpecificationReferenceDeclaration.model_validate(
        "isa/cpuid/BASE/INSTRUCTIONS/FEATURES#MADDSUB"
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
    ("instruction", "path"),
    [
        ("instructions/ADD", ("repcc_observes",)),
        ("instructions/CALLcc", ("flags", "read", "condition")),
        ("instructions/REPcc", ("aliases", 0, "operand")),
    ],
)
def test_rejects_a_name_that_is_not_an_operand(instruction: str, path: tuple[str | int, ...]) -> None:
    data = replaced(_read(instruction), path, "nope")
    with pytest.raises(ValidationError) as caught:
        validate(InstructionDeclaration, data)
    assert error_places(caught.value, data, "not an operand of the instruction: 'nope'") == [path]


def test_repcc_observes_reads_the_reserved_word_before_a_name() -> None:
    validate(InstructionDeclaration, replaced(_read("instructions/ADD"), ("repcc_observes",), "computed"))


def test_rejects_an_unused_operand() -> None:
    add = _read("instructions/ADD")
    data = replaced(add, ("operands",), {**cast(dict[str, object], add["operands"]), "extra": "e"})
    with pytest.raises(ValidationError, match=r"operands no place names: \['extra'\]") as caught:
        validate(InstructionDeclaration, data)
    assert [error["loc"] for error in caught.value.errors()] == [()]


def test_checks_skip_without_a_context() -> None:
    data = replaced(_read("instructions/ADD"), ("forms", 1, "fields", 0, "operand"), "nope")
    InstructionDeclaration.model_validate(data)


def test_scopes_do_not_leak() -> None:
    validate(InstructionDeclaration, _read("instructions/ADD"))
    validate(InstructionDeclaration, _read("instructions/REPcc"))


@pytest.mark.parametrize("operands", [["size"], "size", None])
def test_operands_not_a_mapping_is_a_validation_error(operands: object) -> None:
    with pytest.raises(ValidationError):
        validate(InstructionDeclaration, replaced(_read("instructions/ADD"), ("operands",), operands))


@pytest.mark.parametrize("data", [["ADD"], "ADD", {"title": "t", "description": "d"}])
def test_a_root_that_is_not_an_instruction_is_a_validation_error(data: object) -> None:
    with pytest.raises(ValidationError):
        validate(InstructionDeclaration, data)
