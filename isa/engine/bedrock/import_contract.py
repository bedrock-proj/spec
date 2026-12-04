"""Custom import-linter contract enforcing declared extension dependencies."""

from __future__ import annotations

from collections import deque
from dataclasses import dataclass
from pathlib import Path, PurePosixPath
from typing import Any

from grimp import ImportGraph
from importlinter import Contract, ContractCheck
from importlinter.application import output
from importlinter.contracts._common import format_line_numbers

from bedrock.declaration.entity import Entity
from bedrock.declaration.kind import Kind
from bedrock.declaration.path import Path as DeclPath
from bedrock.declaration.reference import Ref
from bedrock.declaration.specification import Spec, load_directory, resolve_references


class _ExtensionDecl(Entity):
    depends: tuple[Ref[_ExtensionDecl], ...] = ()
    availability: DeclPath


class _ExtensionSpec(Spec):
    pass


_EXTENSION_KIND: Kind[_ExtensionDecl] = Kind(model=_ExtensionDecl, plural="extensions", noun="extension")


@dataclass(frozen=True)
class _DirectImport:
    importer: str
    imported: str
    line_numbers: tuple[int, ...]


@dataclass(frozen=True)
class _ChainGroup:
    upstream_module: str
    downstream_module: str
    chains: list[list[_DirectImport]]


def load_extension_dependencies(spec_root: Path) -> dict[str, set[str]]:
    """Map each extension package name to the extension package names it transitively depends on."""
    base_path = DeclPath.parse("isa")
    spec = _ExtensionSpec(spec_root, base_path)
    extensions = load_directory(spec, _EXTENSION_KIND, "isa", base_path)
    resolve_references(spec)

    result: dict[str, set[str]] = {}
    for ext in extensions:
        ext_name = PurePosixPath(ext.source_file).parent.name
        deps: set[str] = set()
        seen = {ext.path}
        queue: deque[_ExtensionDecl] = deque([ext])
        while queue:
            current = queue.popleft()
            for ref in current.depends:
                target = ref.target
                if target.path not in seen:
                    seen.add(target.path)
                    deps.add(PurePosixPath(target.source_file).parent.name)
                    queue.append(target)
        result[ext_name] = deps
    return result


class ExtensionDependenciesContract(Contract):
    """Forbid an extension package from importing another extension outside its declared `depends`."""

    def __init__(
        self,
        name: str,
        session_options: dict[str, Any],
        contract_options: dict[str, Any],
    ) -> None:
        super().__init__(name, session_options, contract_options)
        self.spec_root = Path(__file__).resolve().parents[3]

    def check(self, graph: ImportGraph, verbose: bool) -> ContractCheck:
        dependencies = load_extension_dependencies(self.spec_root)
        extension_packages = {
            ext: f"bedrock.{ext}" for ext in sorted(dependencies) if f"bedrock.{ext}" in graph.modules
        }
        invalid_chains: list[_ChainGroup] = []

        for ext, source_package in extension_packages.items():
            allowed = dependencies[ext] | {ext}
            for other, target_package in extension_packages.items():
                if other in allowed:
                    continue
                output.verbose_print(
                    verbose,
                    f"Searching for import chains from {source_package} to {target_package}...",
                )
                chains = graph.find_shortest_chains(
                    importer=source_package,
                    imported=target_package,
                    as_packages=True,
                )
                if not chains:
                    continue
                parsed_chains: list[list[_DirectImport]] = []
                for chain in sorted(chains):
                    steps: list[_DirectImport] = []
                    for importer, imported in zip(chain, chain[1:], strict=False):
                        details = graph.get_import_details(importer=importer, imported=imported)
                        line_numbers = tuple(int(item["line_number"]) for item in details)
                        steps.append(
                            _DirectImport(
                                importer=importer,
                                imported=imported,
                                line_numbers=line_numbers,
                            )
                        )
                    parsed_chains.append(steps)
                invalid_chains.append(
                    _ChainGroup(
                        upstream_module=target_package,
                        downstream_module=source_package,
                        chains=parsed_chains,
                    )
                )

        return ContractCheck(kept=not invalid_chains, metadata={"invalid_chains": invalid_chains})

    def render_broken_contract(self, check: ContractCheck) -> None:
        invalid_chains: list[_ChainGroup] = check.metadata["invalid_chains"]
        for chains_data in invalid_chains:
            output.print_error(
                f"{chains_data.downstream_module} is not allowed to import "
                f"{chains_data.upstream_module} (not in depends):"
            )
            output.new_line()
            for chain in chains_data.chains:
                first_line = True
                for direct_import in chain:
                    line_numbers = format_line_numbers(direct_import.line_numbers)
                    import_string = f"{direct_import.importer} -> {direct_import.imported} ({line_numbers})"
                    if first_line:
                        output.print_error(f"-   {import_string}", bold=False)
                        first_line = False
                    else:
                        output.indent_cursor()
                        output.print_error(import_string, bold=False)
                output.new_line()
            output.new_line()
