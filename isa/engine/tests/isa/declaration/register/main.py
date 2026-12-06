from pathlib import Path

import pytest
from pydantic import TypeAdapter, ValidationError

from bedrock.declaration.layout.main import BitLayoutDeclaration
from bedrock.declaration.reference import SpecificationReferenceDeclaration
from bedrock.isa.declaration.register.main import RegisterDeclaration
from bedrock.isa.declaration.register.numbered import NumberedRegisterDeclaration
from bedrock.isa.declaration.register.reset import RegisterResetDeclaration
from bedrock.isa.declaration.register.single import SingleRegisterDeclaration
from tests.specification import ISA, item_files, read_yaml

REGISTER = TypeAdapter[RegisterDeclaration](RegisterDeclaration)


def _load(name: str) -> RegisterDeclaration:
    return REGISTER.validate_python(read_yaml(ISA / f"{name}/register.yaml"))


def _single(name: str) -> SingleRegisterDeclaration:
    register = _load(name)
    assert isinstance(register, SingleRegisterDeclaration)
    return register


# The FP module's registers have their own type.
FILES = item_files(path for path in ISA.rglob("register.yaml") if "FP" not in path.relative_to(ISA).parts)


def test_registers_outside_fp() -> None:
    assert len(FILES) == 28


@pytest.mark.parametrize("path", FILES, ids=lambda path: str(path.relative_to(ISA)))
def test_every_register_reads(path: Path) -> None:
    REGISTER.validate_python(read_yaml(path))


def test_numbered_registers() -> None:
    numbered = [
        path for path in FILES if isinstance(REGISTER.validate_python(read_yaml(path)), NumberedRegisterDeclaration)
    ]
    assert sorted(path.parent.name for path in numbered) == ["GS{n}", "P{n}", "R{n}", "V{n}"]


def test_numbered_template() -> None:
    register = _load("registers/GENERAL/R{n}")
    assert isinstance(register, NumberedRegisterDeclaration)
    assert register.array["n"].end == 15
    assert register.encoding_base == 0


def test_single_encoding() -> None:
    assert _single("registers/SEGMENT/SS").encoding == 1


def test_reset_forms() -> None:
    assert _single("registers/SEGMENT/CS").reset == 0x3FFE
    assert isinstance(_single("registers/SPECIAL/PC").reset, SpecificationReferenceDeclaration)
    assert _single("registers/INTERNAL/TIMEBASE").reset == RegisterResetDeclaration[int](cold=0, warm="preserve")


def test_layout_forms() -> None:
    assert isinstance(_single("registers/STATE/FLAGS").layout, BitLayoutDeclaration)
    assert isinstance(_single("registers/SEGMENT/CS").layout, SpecificationReferenceDeclaration)


NUMBERED = {"description": "d", "array": {"n": {"start": 0, "end": 15}}, "encoding_base": 0}


@pytest.mark.parametrize(
    "data",
    [
        {**NUMBERED, "encoding": 1},
        {"description": "d", "array": {"n": {"start": 0, "end": 15}}},
        {**NUMBERED, "role": "flags"},
        {**NUMBERED, "reset": 0},
        {"description": "d", "encoding_base": 0},
    ],
    ids=[
        "numbered_with_encoding",
        "numbered_without_encoding_base",
        "numbered_with_role",
        "numbered_with_reset",
        "single_base",
    ],
)
def test_rejects_mixed_shapes(data: dict[str, object]) -> None:
    with pytest.raises(ValidationError):
        REGISTER.validate_python(data)


def test_base_rejects_the_fp_role() -> None:
    with pytest.raises(ValidationError):
        REGISTER.validate_python(read_yaml(ISA / "extensions/FP/registers/STATE/FFLAGS/register.yaml"))
