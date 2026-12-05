"""FP extension schema entry module exporting `EXTENSION: ExtensionContract` (D4, D5)."""

from __future__ import annotations

from bedrock.declaration.specification import Spec
from bedrock.fp.ea.form.compact.immediate import FloatImmediateForm
from bedrock.fp.instruction.fflags import FflagsMixin, check_fflags
from bedrock.fp.size import FloatSizeMixin, check_fp_sizes
from bedrock.fp.value_table.condition import (
    FLOAT_CONDITION,
    FloatConditionTable,
    register_float_condition_members,
)
from bedrock.fp.value_table.constant import FloatConstantTable
from bedrock.instruction import Instruction
from bedrock.size import Size
from bedrock.specification.extension import ExtensionContract, ExtraKind


def _check_float_condition(table: object, spec: Spec) -> None:
    if isinstance(table, FloatConditionTable):
        table.check(spec)


EXTENSION = ExtensionContract(
    mixins={
        Size: FloatSizeMixin,
        Instruction: FflagsMixin,
    },
    ea_form_kinds={
        "float_immediate": FloatImmediateForm,
    },
    table_kinds={
        "float_constant": FloatConstantTable,
    },
    extra_kinds=(
        ExtraKind(
            kind=FLOAT_CONDITION,
            register_members=register_float_condition_members,
            check=_check_float_condition,
        ),
    ),
    checks=(check_fp_sizes, check_fflags),
)
