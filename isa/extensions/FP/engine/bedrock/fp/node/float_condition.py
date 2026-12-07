"""`float_condition.yaml` of FP as a node: the table of floating-point conditions."""

from collections.abc import Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import Self

from bedrock.fp.declaration.float_condition import FloatConditionDeclaration
from bedrock.isa.node.field_table import FieldTableNode


@dataclass(frozen=True, slots=True, kw_only=True)
class FloatConditionNode(FieldTableNode):
    """The floating-point conditions, a table that condition fields of FP name."""

    declaration: FloatConditionDeclaration

    @property
    def entry_names(self) -> Sequence[str]:
        return [condition.name for condition in self.declaration.conditions]

    @classmethod
    def of(cls, declaration: FloatConditionDeclaration, name: str, directory: Path, module: Path | None) -> Self:
        """The node of `declaration`, read at `directory`."""
        return cls(name=name, directory=directory, module=module, declaration=declaration)
