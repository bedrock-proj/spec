from pathlib import Path

import pytest

from bedrock.declaration.layout.main import GenericBitLayoutPatternDeclaration
from bedrock.declaration.load_error import DeclarationLoadError
from bedrock.declaration.main import load
from bedrock.declaration.reference import SpecificationReferenceDeclaration
from bedrock.isa.declaration.register.main import RegisterDeclaration
from bedrock.isa.declaration.register.reset import RegisterResetDeclaration
from tests.specification import ISA, item_files


def _load(name: str) -> RegisterDeclaration:
    return load(RegisterDeclaration, ISA / name)


# FP adds a register role, so it reads its registers with its own type.
FILES = item_files(path for path in ISA.rglob("register.yaml") if "FP" not in path.relative_to(ISA).parts)


def test_registers_outside_fp() -> None:
    assert len(FILES) == 28


@pytest.mark.parametrize("path", FILES, ids=lambda path: str(path.relative_to(ISA)))
def test_every_register_reads(path: Path) -> None:
    load(RegisterDeclaration, path.parent)


def test_numbered_registers_have_an_array() -> None:
    numbered = [path for path in FILES if load(RegisterDeclaration, path.parent).array is not None]
    assert sorted(path.parent.name for path in numbered) == ["GS{n}", "P{n}", "R{n}", "V{n}"]


def test_numbered_template() -> None:
    register = _load("registers/GENERAL/R{n}")
    assert register.array is not None and register.array["n"].end == 15
    assert register.encoding_base == 0


def test_single_encoding() -> None:
    assert _load("registers/SEGMENT/SS").encoding == 1


def test_reset_branches() -> None:
    assert _load("registers/SEGMENT/CS").reset == 0x3FFE
    assert isinstance(_load("registers/SPECIAL/PC").reset, SpecificationReferenceDeclaration)
    assert _load("registers/INTERNAL/TIMEBASE").reset == RegisterResetDeclaration[int](cold=0, warm="preserve")


def test_layout_branches() -> None:
    assert isinstance(_load("registers/STATE/FLAGS").layout, GenericBitLayoutPatternDeclaration)
    assert isinstance(_load("registers/SEGMENT/CS").layout, SpecificationReferenceDeclaration)


def test_base_rejects_the_fp_role() -> None:
    with pytest.raises(DeclarationLoadError):
        load(RegisterDeclaration, ISA / "extensions/FP/registers/STATE/FFLAGS")
