"""A forbidden contract whose source modules are the instruction set's packages, found in the declaration tree."""

from importlinter.contracts.forbidden import ForbiddenContract

from bedrock.import_contract.package import BASE_PACKAGE, extension_packages


class InstructionSetForbiddenContract(ForbiddenContract):
    """`forbidden`, with the base package and every extension's engine package as `source_modules`."""

    def __init__(self, name: str, session_options: dict[str, object], contract_options: dict[str, object]) -> None:
        if "source_modules" in contract_options:
            raise ValueError(f"{name}: the instruction set's packages are the source modules; do not list them")
        sources = [BASE_PACKAGE, *extension_packages().values()]
        super().__init__(name, session_options, {**contract_options, "source_modules": sources})
