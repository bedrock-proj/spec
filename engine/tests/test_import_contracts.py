"""The import contracts and package lists in pyproject.toml name every module of the source directories. TOML cannot
reuse a list and an import-linter wildcard cannot name the modules of one directory of a namespace package, so the lists
are written out and this test compares them with the directories.
"""

from __future__ import annotations

import tomllib
from pathlib import Path
from typing import Any

import pytest

SPEC = Path(__file__).resolve().parents[2]
PYPROJECT: dict[str, Any] = tomllib.loads((SPEC / "pyproject.toml").read_text())

ENGINE = "engine"
ISA = "isa/engine"
ELF = "elf/engine"
C_ABI = "c/abi/engine"
EXTENSIONS = sorted(str(path.parent.relative_to(SPEC)) for path in SPEC.glob("isa/extensions/*/engine/bedrock"))
SOURCES = [ENGINE, ISA, *EXTENSIONS, ELF, C_ABI]

# The engine directory also holds the common generator, which the engine core does not know.
GENERATOR_MODULES = {"bedrock.generator"}

# The ISA engine directory also holds the document and TableGen generators.
ISA_GENERATORS = {"bedrock.document", "bedrock.tablegen"}


def modules(directory: str) -> set[str]:
    """The top-level modules of the bedrock namespace package that directory holds."""
    found = set()
    for child in (SPEC / directory / "bedrock").iterdir():
        if child.is_file() and child.suffix == ".py" and child.stem != "__init__":
            found.add(f"bedrock.{child.stem}")
        elif child.is_dir() and not child.name.startswith(("_", ".")) and any(child.rglob("*.py")):
            found.add(f"bedrock.{child.name}")
    return found


ENGINE_MODULES = modules(ENGINE) - GENERATOR_MODULES
ISA_MODULES = modules(ISA) - ISA_GENERATORS
EXTENSION_MODULES = set().union(*(modules(directory) for directory in EXTENSIONS))
ELF_MODULES = modules(ELF)
C_ABI_MODULES = modules(C_ABI)
ALL_MODULES = set().union(*(modules(directory) for directory in SOURCES))

# Each contract's source and forbidden modules, from what its name says.
CONTRACTS = {
    "The engine does not know the ISA": (ENGINE_MODULES, ALL_MODULES - ENGINE_MODULES),
    "The ISA engine does not know an extension's engine": (ISA_MODULES, EXTENSION_MODULES),
    "The ISA engine does not know the document and TableGen generators": (
        ISA_MODULES,
        ISA_GENERATORS | GENERATOR_MODULES,
    ),
    "The common generator does not know the ISA": (
        GENERATOR_MODULES,
        ALL_MODULES - ENGINE_MODULES - GENERATOR_MODULES,
    ),
    "The ISA does not know the ELF ABI": (ISA_MODULES | ISA_GENERATORS | EXTENSION_MODULES, ELF_MODULES),
    "The ISA and the ELF ABI do not know the C ABI": (
        ISA_MODULES | ISA_GENERATORS | EXTENSION_MODULES | ELF_MODULES,
        C_ABI_MODULES,
    ),
    "The TableGen generator does not know the document generator": (
        {"bedrock.tablegen"},
        {"bedrock.document"} | GENERATOR_MODULES,
    ),
}


def test_every_contract_is_checked() -> None:
    written = [contract["name"] for contract in PYPROJECT["tool"]["importlinter"]["contracts"]]
    assert sorted(written) == sorted(CONTRACTS)


@pytest.mark.parametrize("name", CONTRACTS)
def test_contract_names_every_module(name: str) -> None:
    (contract,) = (found for found in PYPROJECT["tool"]["importlinter"]["contracts"] if found["name"] == name)
    sources, forbidden = CONTRACTS[name]
    assert set(contract["source_modules"]) == sources
    assert set(contract["forbidden_modules"]) == forbidden


def test_package_lists_name_every_source_directory() -> None:
    wheel = PYPROJECT["tool"]["hatch"]["build"]["targets"]["wheel"]
    assert wheel["packages"] == [f"{directory}/bedrock" for directory in SOURCES]
    assert wheel["dev-mode-dirs"] == SOURCES
    assert PYPROJECT["tool"]["pytest"]["ini_options"]["pythonpath"] == SOURCES
    assert PYPROJECT["tool"]["pyright"]["extraPaths"] == SOURCES
