"""An import contract read from the modules' `depends`: a module imports only the extensions it builds on."""

from collections.abc import Mapping, Sequence

from grimp import ImportGraph
from importlinter.contracts.forbidden import ForbiddenContract
from importlinter.domain.contract import Contract, ContractCheck

from bedrock.declaration.main import load
from bedrock.import_contract.package import BASE_PACKAGE, ISA, extension_packages
from bedrock.isa.declaration.extension import ExtensionDeclaration


def _depends() -> Mapping[str, Sequence[str]]:
    """Each extension's name, mapped to the names of the extensions it depends on."""
    depends: dict[str, Sequence[str]] = {}
    for path in sorted((ISA / "extensions").glob("*/extension.yaml")):
        extension = load(ExtensionDeclaration, path.parent)
        if any(reference.path[:-1] != ("extensions",) for reference in extension.depends):
            raise ValueError(f"{path}: `depends` names something other than an extension")
        depends[path.parent.name] = [reference.path[-1] for reference in extension.depends]
    return depends


def _built_on(name: str, depends: Mapping[str, Sequence[str]]) -> set[str]:
    # Python imports run on: an extension that imports one it depends on also reaches that one's own depends.
    reached: set[str] = set()
    pending = list(depends[name])
    while pending:
        other = pending.pop()
        if other not in reached:
            reached.add(other)
            pending.extend(depends[other])
    return reached


class ExtensionImportContract(Contract):
    """The base module imports no extension package, and an extension imports no extension package but those it
    depends on, directly or through another. An extension without an engine package has nothing to check."""

    def _forbidden(self) -> Sequence[ForbiddenContract]:
        depends = _depends()
        packages = extension_packages()
        sources = [
            (BASE_PACKAGE, set[str]()),
            *((package, _built_on(name, depends)) for name, package in packages.items()),
        ]
        contracts: list[ForbiddenContract] = []
        for source, allowed in sources:
            forbidden = sorted(
                package for name, package in packages.items() if package != source and name not in allowed
            )
            if forbidden:
                options = {"source_modules": [source], "forbidden_modules": forbidden}
                contracts.append(ForbiddenContract(f"{self.name}: {source}", self.session_options, options))
        return contracts

    def check(self, graph: ImportGraph, verbose: bool) -> ContractCheck:
        broken = [
            (contract, result) for contract in self._forbidden() if not (result := contract.check(graph, verbose)).kept
        ]
        return ContractCheck(kept=not broken, metadata={"broken": broken})

    def render_broken_contract(self, check: ContractCheck) -> None:
        broken: list[tuple[ForbiddenContract, ContractCheck]] = check.metadata["broken"]
        for contract, result in broken:
            contract.render_broken_contract(result)
