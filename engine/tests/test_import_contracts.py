"""The import contracts and package lists in pyproject.toml name every module of the source directories. TOML cannot
reuse a list and an import-linter wildcard cannot name the modules of one directory of a namespace package, so the lists
are written out and this test compares them with the directories.

Each module is named below as what it is: a model that consumers ask, or a consumer (a generator or the assembler). A
module of the source directories that no set names fails the classification test, so a new module cannot join the
contracts on the model side by default.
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

# The engine core: the load framework that knows no specification.
ENGINE_CORE = {
    "bedrock.attachment",
    "bedrock.bits",
    "bedrock.collection",
    "bedrock.entity",
    "bedrock.errors",
    "bedrock.format",
    "bedrock.key",
    "bedrock.loader",
    "bedrock.path",
    "bedrock.local_name",
    "bedrock.ref",
    "bedrock.schema_extension",
    "bedrock.slot",
    "bedrock.spec",
    "bedrock.value_set",
    "bedrock.value_table",
}
# The common part of the document generators, in the engine directory.
COMMON_GENERATOR = {"bedrock.generator"}

ISA_MODEL = {
    "bedrock.base",
    "bedrock.control_register",
    "bedrock.cpuid",
    "bedrock.debug",
    "bedrock.ea",
    "bedrock.event",
    "bedrock.instruction",
    "bedrock.isa",
    "bedrock.notation",
    "bedrock.opcode_space",
    "bedrock.operand_table",
    "bedrock.page_table",
    "bedrock.register",
    "bedrock.reset",
    "bedrock.size",
    "bedrock.slot_record",
    "bedrock.stack_record",
    "bedrock.state_record",
    "bedrock.table_values",
    "bedrock.term",
    "bedrock.unit",
    "bedrock.value_constraint",
    "bedrock.variant",
}
ISA_DOCUMENT = {"bedrock.document"}
ISA_TABLEGEN = {"bedrock.tablegen"}
ISA_ASSEMBLER = {"bedrock.statement"}
ISA_CONSUMERS = ISA_DOCUMENT | ISA_TABLEGEN | ISA_ASSEMBLER

# Each extension's package, its model modules, and its part of each base consumer.
EXTENSION_PACKAGES = {"bedrock.cfi", "bedrock.fp", "bedrock.fptransa", "bedrock.vector"}
EXTENSION_MODEL = {
    "bedrock.cfi.extension",
    "bedrock.cfi.landing",
    "bedrock.fp.condition",
    "bedrock.fp.constant",
    "bedrock.fp.ea",
    "bedrock.fp.extension",
    "bedrock.fp.fflags",
    "bedrock.fp.float_format",
    "bedrock.fptransa.accuracy",
    "bedrock.fptransa.extension",
    "bedrock.vector.extension",
    "bedrock.vector.max_vlen",
    "bedrock.vector.operand",
    "bedrock.vector.width",
}
EXTENSION_DOCUMENT = {"bedrock.fp.document", "bedrock.fptransa.document"}
EXTENSION_TABLEGEN = {"bedrock.fp.tablegen", "bedrock.vector.tablegen"}
EXTENSION_ASSEMBLER = {"bedrock.fp.statement", "bedrock.vector.statement"}
EXTENSION_CONSUMERS = EXTENSION_DOCUMENT | EXTENSION_TABLEGEN | EXTENSION_ASSEMBLER

ELF_MODEL = {
    "bedrock.elf.abi",
    "bedrock.elf.code_model",
    "bedrock.elf.dwarf",
    "bedrock.elf.header",
    "bedrock.elf.kinds",
    "bedrock.elf.linking",
    "bedrock.elf.loading",
    "bedrock.elf.owner",
    "bedrock.elf.property",
    "bedrock.elf.relocation",
    "bedrock.elf.slot_list",
    "bedrock.elf.statement",
    "bedrock.elf.tls",
    "bedrock.elf.words",
}
ELF_DOCUMENT = {"bedrock.elf.document"}
C_ABI_MODEL = {
    "bedrock.c_abi.abi",
    "bedrock.c_abi.atomic",
    "bedrock.c_abi.call_relocation",
    "bedrock.c_abi.data_model",
    "bedrock.c_abi.helper",
    "bedrock.c_abi.kinds",
    "bedrock.c_abi.memory_order",
    "bedrock.c_abi.preservation",
    "bedrock.c_abi.returns",
    "bedrock.c_abi.stack",
}
C_ABI_DOCUMENT = {"bedrock.c_abi.document"}

ISA_ALL = ISA_MODEL | ISA_CONSUMERS | EXTENSION_PACKAGES
ALL_MODULES = ENGINE_CORE | COMMON_GENERATOR | ISA_ALL | {"bedrock.elf", "bedrock.c_abi"}


def children(package: Path, name: str) -> set[str]:
    """The modules and packages directly in package, whose module name is name."""
    found = set()
    for child in package.iterdir():
        if child.is_file() and child.suffix == ".py" and child.stem != "__init__":
            found.add(f"{name}.{child.stem}")
        elif child.is_dir() and not child.name.startswith(("_", ".")) and any(child.rglob("*.py")):
            found.add(f"{name}.{child.name}")
    return found


def modules(directory: str) -> set[str]:
    """The top-level modules of the bedrock namespace package that directory holds."""
    return children(SPEC / directory / "bedrock", "bedrock")


def submodules(directory: str) -> set[str]:
    """The modules of the one package that directory holds (an extension, the ELF ABI, the C ABI)."""
    (package,) = modules(directory)
    return children(SPEC / directory / "bedrock" / package.removeprefix("bedrock."), package)


def _in_package(names: set[str], directory: str) -> set[str]:
    """The names inside the one package that directory holds."""
    (package,) = modules(directory)
    return {name for name in names if name.startswith(f"{package}.")}


CLASSIFIED = {
    ENGINE: (modules, ENGINE_CORE | COMMON_GENERATOR),
    ISA: (modules, ISA_MODEL | ISA_CONSUMERS),
    **{
        directory: (submodules, _in_package(EXTENSION_MODEL | EXTENSION_CONSUMERS, directory))
        for directory in EXTENSIONS
    },
    ELF: (submodules, ELF_MODEL | ELF_DOCUMENT),
    C_ABI: (submodules, C_ABI_MODEL | C_ABI_DOCUMENT),
}

# Each forbidden contract's source and forbidden modules, from what its name says.
FORBIDDEN = {
    "The engine does not know the ISA": (ENGINE_CORE, ALL_MODULES - ENGINE_CORE),
    "The ISA model does not know an extension's engine": (ISA_MODEL, EXTENSION_PACKAGES),
    "The base consumers do not know an extension's engine": (ISA_CONSUMERS, EXTENSION_PACKAGES),
    "The ISA model does not know the generators or the assembler": (
        ISA_MODEL | EXTENSION_MODEL,
        ISA_CONSUMERS | EXTENSION_CONSUMERS | COMMON_GENERATOR,
    ),
    "The common generator does not know the ISA": (
        COMMON_GENERATOR,
        ALL_MODULES - ENGINE_CORE - COMMON_GENERATOR,
    ),
    "Only the document generators use the common generator": (
        ISA_TABLEGEN | ISA_ASSEMBLER | EXTENSION_TABLEGEN | EXTENSION_ASSEMBLER,
        COMMON_GENERATOR,
    ),
    "The ISA does not know the ELF ABI": (ISA_ALL, {"bedrock.elf"}),
    "The ISA and the ELF ABI do not know the C ABI": (ISA_ALL | {"bedrock.elf"}, {"bedrock.c_abi"}),
    "The ELF and C ABI models do not know their documents": (
        ELF_MODEL | C_ABI_MODEL,
        ELF_DOCUMENT | C_ABI_DOCUMENT,
    ),
}
# Each independence contract's modules: none of them imports another.
INDEPENDENT = {"The ISA consumers do not know each other": ISA_CONSUMERS}
# Contracts over every package of the root: no sibling packages import each other in a cycle, at any depth.
ACYCLIC = {"No package imports its siblings in a cycle"}


def contract(name: str) -> dict[str, Any]:
    (found,) = (each for each in PYPROJECT["tool"]["importlinter"]["contracts"] if each["name"] == name)
    return found


@pytest.mark.parametrize("directory", CLASSIFIED)
def test_every_module_is_classified(directory: str) -> None:
    found, classified = CLASSIFIED[directory]
    assert found(directory) == classified


def test_every_extension_package_is_classified() -> None:
    assert set().union(*(modules(directory) for directory in EXTENSIONS)) == EXTENSION_PACKAGES


def test_every_contract_is_checked() -> None:
    written = [each["name"] for each in PYPROJECT["tool"]["importlinter"]["contracts"]]
    assert sorted(written) == sorted([*FORBIDDEN, *INDEPENDENT, *ACYCLIC])


@pytest.mark.parametrize("name", FORBIDDEN)
def test_forbidden_contract_names_every_module(name: str) -> None:
    sources, forbidden = FORBIDDEN[name]
    assert contract(name)["type"] == "forbidden"
    assert set(contract(name)["source_modules"]) == sources
    assert set(contract(name)["forbidden_modules"]) == forbidden


@pytest.mark.parametrize("name", INDEPENDENT)
def test_independence_contract_names_every_module(name: str) -> None:
    assert contract(name)["type"] == "independence"
    assert set(contract(name)["modules"]) == INDEPENDENT[name]


@pytest.mark.parametrize("name", sorted(ACYCLIC))
def test_acyclic_contract_covers_the_root(name: str) -> None:
    assert contract(name)["type"] == "acyclic_siblings"
    assert contract(name)["ancestors"] == [PYPROJECT["tool"]["importlinter"]["root_package"]]
    assert "depth" not in contract(name) and "skip_descendants" not in contract(name)


def test_package_lists_name_every_source_directory() -> None:
    wheel = PYPROJECT["tool"]["hatch"]["build"]["targets"]["wheel"]
    assert wheel["packages"] == [f"{directory}/bedrock" for directory in SOURCES]
    assert wheel["dev-mode-dirs"] == SOURCES
    assert PYPROJECT["tool"]["pytest"]["ini_options"]["pythonpath"] == SOURCES
    assert PYPROJECT["tool"]["pyright"]["extraPaths"] == SOURCES
