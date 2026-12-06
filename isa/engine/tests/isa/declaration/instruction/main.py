from pathlib import Path

import pytest
from pydantic import ValidationError

from bedrock.declaration.main import load
from bedrock.declaration.reference import SpecificationReferenceDeclaration
from bedrock.isa.declaration.instruction.flags.condition import InstructionFlagsConditionDeclaration
from bedrock.isa.declaration.instruction.implicit.memory import InstructionImplicitMemoryDeclaration
from bedrock.isa.declaration.instruction.implicit.register import InstructionImplicitRegisterDeclaration
from bedrock.isa.declaration.instruction.implicit.stack import InstructionImplicitStackDeclaration
from bedrock.isa.declaration.instruction.main import InstructionDeclaration
from tests.specification import ISA

# FP and the modules that build on it (FPTRANSA, VECTORFP) read their instructions with FP's type, and VECTOR with its
# own.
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


def test_implicit_operands_by_kind() -> None:
    memory = _load("instructions/SAVE").implicit["memory"]
    assert isinstance(memory, InstructionImplicitMemoryDeclaration) and memory.access == "write"
    assert any(
        isinstance(implicit, InstructionImplicitRegisterDeclaration)
        for path in FILES
        for implicit in load(InstructionDeclaration, path).implicit.values()
    )
    assert any(
        isinstance(implicit, InstructionImplicitStackDeclaration)
        for implicit in _load("extensions/CFI/instructions/PRET").implicit.values()
    )


def test_required_cpuid_is_a_reference() -> None:
    assert _load("instructions/MADD").required_cpuid == SpecificationReferenceDeclaration.model_validate(
        "isa/cpuid/BASE/INSTRUCTIONS/FEATURES#MADDSUB"
    )


def test_rejects_an_fp_key() -> None:
    with pytest.raises(ValidationError):
        InstructionDeclaration.model_validate(_minimal(fflags={"write": {"OF": "accrued"}}))


def test_needs_forms() -> None:
    with pytest.raises(ValidationError):
        InstructionDeclaration.model_validate({"title": "t", "description": "d"})
