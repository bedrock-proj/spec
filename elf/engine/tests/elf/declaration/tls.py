import pytest
from pydantic import ValidationError

from bedrock.declaration.main import load
from bedrock.elf.declaration.tls import TlsDeclaration, TlsModelDeclaration
from tests.specification import ELF


def test_tls_models_read() -> None:
    models = load(TlsDeclaration, ELF / "tls.yaml").models
    assert [(model.name, len(model.relocations)) for model in models] == [("local-exec", 2), ("TLSDESC", 4)]
    assert models[0].relocations[0].path == ("relocations", "R_BEDROCK_TLS_OFFSET32S")


def test_rejects_a_relocation_that_is_not_a_reference() -> None:
    with pytest.raises(ValidationError):
        TlsModelDeclaration.model_validate({"name": "local-exec", "relocations": ["R_BEDROCK_TLS_OFFSET32S"]})
