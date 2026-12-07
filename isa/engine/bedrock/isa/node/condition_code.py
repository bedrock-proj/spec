"""`condition_code.yaml` as a node: the table of condition codes."""

from collections.abc import Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import Self

from bedrock.isa.declaration.condition_code import ConditionCodeDeclaration
from bedrock.isa.node.field_table import FieldTableNode


@dataclass(frozen=True, slots=True, kw_only=True)
class ConditionCodeNode(FieldTableNode):
    """The condition codes, a table that condition fields name."""

    declaration: ConditionCodeDeclaration

    @property
    def entry_names(self) -> Sequence[str]:
        return [condition.name for condition in self.declaration.conditions]

    @classmethod
    def of(cls, declaration: ConditionCodeDeclaration, name: str, directory: Path, module: Path | None) -> Self:
        """The node of `declaration`, read at `directory`."""
        return cls(name=name, directory=directory, module=module, declaration=declaration)
