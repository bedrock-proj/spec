import pytest
from grimp import ImportGraph
from importlinter.configuration import configure

from bedrock.import_contract.extension import ExtensionImportContract

# `lint-imports` sets up import-linter's settings (its timer among them) before it checks a contract.
configure()

PACKAGES = ["bedrock.isa", "bedrock.cfi", "bedrock.fp", "bedrock.fptransa", "bedrock.vector", "bedrock.vectorfp"]


def _graph(*imports: tuple[str, str]) -> ImportGraph:
    graph = ImportGraph()
    for package in PACKAGES:
        graph.add_module(package)
    for importer, imported in imports:
        graph.add_import(importer=importer, imported=imported, line_number=1, line_contents=f"import {imported}")
    return graph


def _kept(*imports: tuple[str, str]) -> bool:
    contract = ExtensionImportContract("depends", {"root_packages": ["bedrock"]}, {})
    return contract.check(_graph(*imports), verbose=False).kept


def test_keeps_imports_the_depends_allow() -> None:
    assert _kept(("bedrock.fp", "bedrock.isa"), ("bedrock.fptransa", "bedrock.fp"))


def test_keeps_imports_of_every_module_in_the_depends() -> None:
    assert _kept(("bedrock.vectorfp", "bedrock.fp"), ("bedrock.vectorfp", "bedrock.vector"))


@pytest.mark.parametrize(
    "imports",
    [
        [("bedrock.isa", "bedrock.fp")],
        [("bedrock.fp", "bedrock.vector")],
        [("bedrock.fp", "bedrock.fptransa")],
        [("bedrock.fptransa", "bedrock.cfi")],
        [("bedrock.vectorfp", "bedrock.fptransa")],
        # Through a module it may import, FPTRANSA still must not reach VECTOR.
        [("bedrock.fptransa", "bedrock.fp"), ("bedrock.fp", "bedrock.vector")],
    ],
)
def test_breaks_on_an_import_the_depends_do_not_allow(imports: list[tuple[str, str]]) -> None:
    assert not _kept(*imports)
