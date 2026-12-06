from collections import Counter

import pytest

from bedrock.c_abi.declaration.specification import SpecificationDeclaration
from bedrock.declaration.main import load
from tests.specification import C_ABI, files_read


def test_reads_the_c_abi() -> None:
    c_abi = load(SpecificationDeclaration, C_ABI)
    assert len(c_abi.helpers.items) == 50


def test_reads_every_c_abi_file(monkeypatch: pytest.MonkeyPatch) -> None:
    paths = files_read(monkeypatch, SpecificationDeclaration, C_ABI)
    engine = C_ABI / "engine"
    assert paths == Counter(path for path in C_ABI.rglob("*.yaml") if engine not in path.parents)
