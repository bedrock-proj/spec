import pytest

from bedrock.declaration.main import load
from bedrock.isa.declaration.register.group import RegisterGroupDeclaration
from bedrock.isa.declaration.register.group_augments import RegisterGroupAugmentsDeclaration
from bedrock.vector.declaration.module import ModuleDeclaration
from tests.specification import ISA, extension_files, files_read

VECTOR = ISA / "extensions/VECTOR"


def test_reads_vector() -> None:
    module = load(ModuleDeclaration, VECTOR)
    groups = module.registers.groups.items
    assert type(groups["STATE"].group) is RegisterGroupAugmentsDeclaration
    assert type(groups["PREDICATE"].group) is RegisterGroupDeclaration
    assert len(module.instructions.items) == 101


def test_reads_every_vector_file(monkeypatch: pytest.MonkeyPatch) -> None:
    assert files_read(monkeypatch, ModuleDeclaration, VECTOR) == extension_files(VECTOR)
