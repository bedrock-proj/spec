from collections import Counter

import pytest

from bedrock.declaration.main import load
from bedrock.fptransa.declaration.module import ModuleDeclaration
from tests.specification import ISA, files_read

FPTRANSA = ISA / "extensions/FPTRANSA"


def test_reads_fptransa() -> None:
    module = load(ModuleDeclaration, FPTRANSA)
    assert len(module.instructions.items) == 19


def test_reads_every_fptransa_file(monkeypatch: pytest.MonkeyPatch) -> None:
    assert files_read(monkeypatch, ModuleDeclaration, FPTRANSA) == Counter(FPTRANSA.rglob("*.yaml"))
