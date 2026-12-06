from typing import cast

import pytest
from pydantic import ValidationError

from bedrock.declaration.main import Declaration, validate
from bedrock.elf.declaration.got import GotDeclaration
from bedrock.elf.declaration.plt import PltDeclaration
from bedrock.elf.declaration.properties import ProgramPropertiesDeclaration
from bedrock.elf.declaration.section_flags import SectionFlagsDeclaration
from bedrock.elf.declaration.tcb import TcbDeclaration
from bedrock.elf.declaration.tls import TlsDeclaration
from bedrock.elf.declaration.tlsdesc import TlsDescriptorDeclaration
from tests.specification import ELF, at, read_yaml, replaced

ROOT = ELF

PLACES: list[tuple[type[Declaration], str, tuple[str | int, ...]]] = [
    (ProgramPropertiesDeclaration, "properties.yaml", ("properties",)),
    (ProgramPropertiesDeclaration, "properties.yaml", ("properties", 0, "bits")),
    (ProgramPropertiesDeclaration, "properties.yaml", ("properties", 3, "values")),
    (SectionFlagsDeclaration, "section_flags.yaml", ("flags",)),
    (GotDeclaration, "got.yaml", ("slots",)),
    (TcbDeclaration, "tcb.yaml", ("slots",)),
    (TlsDescriptorDeclaration, "tlsdesc.yaml", ("slots",)),
    (PltDeclaration, "plt.yaml", ("forms",)),
    (TlsDeclaration, "tls.yaml", ("models",)),
]


@pytest.mark.parametrize(
    ("declaration", "file", "path"), PLACES, ids=lambda value: value.__name__ if isinstance(value, type) else str(value)
)
def test_a_list_collection_place_rejects_a_repeated_name(
    declaration: type[Declaration], file: str, path: tuple[str | int, ...]
) -> None:
    data = read_yaml(ROOT / file)
    items = cast(list[object], at(data, path))
    with pytest.raises(ValidationError) as caught:
        validate(declaration, replaced(data, path, [*items, items[0]]))
    assert caught.value.errors()[0]["loc"] == path
