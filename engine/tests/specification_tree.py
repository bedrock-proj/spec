from collections import Counter
from pathlib import Path

import pytest

import bedrock.c_abi.declaration.specification
import bedrock.cfi.declaration.module
import bedrock.elf.declaration.specification
import bedrock.fp.declaration.module
import bedrock.fptransa.declaration.module
import bedrock.isa.declaration.module.extension
import bedrock.isa.declaration.module.main
import bedrock.vector.declaration.module
import bedrock.vectorfp.declaration.module
from bedrock.declaration.directory import DirectoryDeclaration
from tests.specification import C_ABI, ELF, ISA, files_read

EXTENSIONS = ISA / "extensions"

# Where reading starts: the base module, what each extension adds in its directory, the ELF ABI and the C ABI.
STARTING_POINTS: list[tuple[type[DirectoryDeclaration], Path]] = [
    (bedrock.isa.declaration.module.main.ModuleDeclaration, ISA),
    (bedrock.cfi.declaration.module.ModuleDeclaration, EXTENSIONS / "CFI"),
    (bedrock.fp.declaration.module.ModuleDeclaration, EXTENSIONS / "FP"),
    (bedrock.fptransa.declaration.module.ModuleDeclaration, EXTENSIONS / "FPTRANSA"),
    (bedrock.vector.declaration.module.ModuleDeclaration, EXTENSIONS / "VECTOR"),
    (bedrock.vectorfp.declaration.module.ModuleDeclaration, EXTENSIONS / "VECTORFP"),
    (bedrock.isa.declaration.module.extension.ExtensionModuleDeclaration, EXTENSIONS / "WAIT"),
    (bedrock.elf.declaration.specification.SpecificationDeclaration, ELF),
    (bedrock.c_abi.declaration.specification.SpecificationDeclaration, C_ABI),
]


def test_the_starting_points_read_every_file() -> None:
    paths: Counter[Path] = Counter()
    for declaration, directory in STARTING_POINTS:
        with pytest.MonkeyPatch.context() as monkeypatch:
            paths += files_read(monkeypatch, declaration, directory)
    # Every module and ABI keeps its engine in `engine/` of its directory, as `extension_files` takes it.
    engines = [directory / "engine" for _, directory in STARTING_POINTS]
    every = [
        path
        for directory in (ISA, ELF, C_ABI)
        for path in directory.rglob("*.yaml")
        if not any(engine in path.parents for engine in engines)
    ]
    assert len(every) == 877
    assert paths == Counter(every)
