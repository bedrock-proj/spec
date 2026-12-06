from pathlib import Path

import pytest
from pydantic import TypeAdapter

from bedrock.fp.declaration.register.main import RegisterDeclaration
from bedrock.fp.declaration.register.single import SingleRegisterDeclaration
from bedrock.isa.declaration.register.numbered import NumberedRegisterDeclaration
from tests.specification import ISA, item_files, read_yaml

FP = ISA / "extensions/FP"
REGISTER = TypeAdapter[RegisterDeclaration](RegisterDeclaration)


FILES = item_files(FP.rglob("register.yaml"))


def test_fp_registers() -> None:
    assert len(FILES) == 4


@pytest.mark.parametrize("path", FILES, ids=lambda path: str(path.relative_to(FP)))
def test_every_fp_register_reads(path: Path) -> None:
    REGISTER.validate_python(read_yaml(path))


def test_fflags_role() -> None:
    register = REGISTER.validate_python(read_yaml(FP / "registers/STATE/FFLAGS/register.yaml"))
    assert isinstance(register, SingleRegisterDeclaration) and register.role == "fflags"


def test_float_registers_are_numbered() -> None:
    register = REGISTER.validate_python(read_yaml(FP / "registers/FLOAT/F{n}/register.yaml"))
    assert isinstance(register, NumberedRegisterDeclaration)


def test_base_roles_stay() -> None:
    register = REGISTER.validate_python({"description": "d", "role": "flags"})
    assert isinstance(register, SingleRegisterDeclaration) and register.role == "flags"
