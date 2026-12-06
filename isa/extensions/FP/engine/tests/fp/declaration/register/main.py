from pathlib import Path

import pytest

from bedrock.declaration.main import load
from bedrock.fp.declaration.register.main import RegisterDeclaration
from tests.specification import ISA, item_files

FP = ISA / "extensions/FP"


FILES = item_files(FP.rglob("register.yaml"))


def test_fp_registers() -> None:
    assert len(FILES) == 4


@pytest.mark.parametrize("path", FILES, ids=lambda path: str(path.relative_to(FP)))
def test_every_fp_register_reads(path: Path) -> None:
    load(RegisterDeclaration, path)


def test_fflags_role() -> None:
    assert load(RegisterDeclaration, FP / "registers/STATE/FFLAGS/register.yaml").role == "fflags"


def test_float_registers_are_numbered() -> None:
    assert load(RegisterDeclaration, FP / "registers/FLOAT/F{n}/register.yaml").array is not None


def test_base_roles_stay() -> None:
    assert RegisterDeclaration.model_validate({"description": "d", "role": "flags"}).role == "flags"
