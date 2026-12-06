"""`helper.yaml` under `helpers/` as a node: a runtime helper."""

from dataclasses import dataclass
from pathlib import Path
from typing import Self

from bedrock.c_abi.declaration.helper import RuntimeHelperDeclaration
from bedrock.node.main import Node


@dataclass(frozen=True, slots=True, kw_only=True)
class RuntimeHelperNode(Node):
    """A runtime helper. Its C types are names of `c/abi/types`, which the root checks (D15)."""

    declaration: RuntimeHelperDeclaration

    @classmethod
    def of(cls, declaration: RuntimeHelperDeclaration, name: str, directory: Path, module: Path | None) -> Self:
        """The node of `declaration`, read at `directory`."""
        return cls(name=name, directory=directory, module=module, declaration=declaration)
