from collections import Counter

import pytest

from bedrock.declaration.main import load
from bedrock.vectorfp.declaration.module import ModuleDeclaration
from tests.specification import ISA, files_read

VECTORFP = ISA / "extensions/VECTORFP"


def test_reads_vectorfp() -> None:
    module = load(ModuleDeclaration, VECTORFP)
    assert len(module.instructions.items) == 37


def test_reads_every_vectorfp_file(monkeypatch: pytest.MonkeyPatch) -> None:
    assert files_read(monkeypatch, ModuleDeclaration, VECTORFP) == Counter(VECTORFP.rglob("*.yaml"))
