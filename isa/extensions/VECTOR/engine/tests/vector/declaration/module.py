from collections import Counter

import pytest

from bedrock.declaration.main import load
from bedrock.vector.declaration.module import ModuleDeclaration
from tests.specification import ISA, files_read

VECTOR = ISA / "extensions/VECTOR"


def test_reads_vector() -> None:
    module = load(ModuleDeclaration, VECTOR)
    groups = module.registers.groups.items
    assert groups["STATE"].group is None
    assert groups["PREDICATE"].group is not None
    assert len(module.instructions.items) == 101


def test_reads_every_vector_file(monkeypatch: pytest.MonkeyPatch) -> None:
    assert files_read(monkeypatch, ModuleDeclaration, VECTOR) == Counter(VECTOR.rglob("*.yaml"))
