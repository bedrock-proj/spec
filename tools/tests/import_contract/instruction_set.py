import pytest
from grimp import ImportGraph
from importlinter.configuration import configure

from bedrock.import_contract.instruction_set import InstructionSetForbiddenContract

# `lint-imports` sets up import-linter's settings (its timer among them) before it checks a contract.
configure()

PACKAGES = [
    "bedrock.isa",
    "bedrock.cfi",
    "bedrock.fp",
    "bedrock.fptransa",
    "bedrock.vector",
    "bedrock.vectorfp",
    "bedrock.elf",
]
SESSION: dict[str, object] = {"root_packages": ["bedrock"]}


def _kept(importer: str, imported: str) -> bool:
    graph = ImportGraph()
    for package in PACKAGES:
        graph.add_module(package)
    graph.add_import(importer=importer, imported=imported, line_number=1, line_contents=f"import {imported}")
    contract = InstructionSetForbiddenContract("isa", SESSION, {"forbidden_modules": ["bedrock.elf"]})
    return contract.check(graph, verbose=False).kept


@pytest.mark.parametrize(
    "importer", ["bedrock.isa", "bedrock.cfi", "bedrock.fp", "bedrock.fptransa", "bedrock.vector", "bedrock.vectorfp"]
)
def test_every_instruction_set_package_is_a_source(importer: str) -> None:
    assert not _kept(importer, "bedrock.elf")


def test_keeps_an_import_into_the_instruction_set() -> None:
    assert _kept("bedrock.elf", "bedrock.isa")


def test_rejects_listed_source_modules() -> None:
    with pytest.raises(ValueError, match="do not list them"):
        InstructionSetForbiddenContract(
            "isa", SESSION, {"source_modules": ["bedrock.isa"], "forbidden_modules": ["bedrock.elf"]}
        )
