from __future__ import annotations

from bedrock.constraint_reason.table import ConstraintReasonTable
from bedrock.loader.kind import DeclarationKind
from bedrock.unit import Unit

CONSTRAINT_REASON = DeclarationKind[Unit, ConstraintReasonTable](
    "constraint_reason", "constraint_reason.yaml", ConstraintReasonTable
)
