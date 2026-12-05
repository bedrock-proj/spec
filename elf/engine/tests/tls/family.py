"""The TLS relocation families (elf-abi/thread-local-storage, U-163)."""

from __future__ import annotations

from collections.abc import Callable

import pytest

from bedrock.declaration.error import LoadError
from bedrock.declaration.path import Path
from bedrock.elf.specification import ElfAbi
from bedrock.elf.tls.family import TlsFamilies


def test_relocations_of_each_model(elf: ElfAbi) -> None:
    families = elf.require(Path.parse("elf/TLS"), TlsFamilies)
    found = {family.name: [ref.target.name for ref in family.relocations] for family in families.models}
    assert found == {
        "local-exec": ["R_BEDROCK_TLS_OFFSET32S", "R_BEDROCK_TLS_OFFSET64"],
        "TLSDESC": [
            "R_BEDROCK_TLSDESC_GOTPCREL32S",
            "R_BEDROCK_TLSDESC_GOTPCREL64",
            "R_BEDROCK_TLSDESC_CALL",
            "R_BEDROCK_TLSDESC",
        ],
    }


def test_missing_relocation(changed: Callable[..., ElfAbi]) -> None:
    with pytest.raises(LoadError, match="unresolved reference elf/relocations/R_BEDROCK_TLS_OFFSET16"):
        changed(("elf/tls.yaml", "R_BEDROCK_TLS_OFFSET64]", "R_BEDROCK_TLS_OFFSET16]"))
