"""Unit tests for FP extension models: FloatFormat, FEA, FloatConditionTable, FloatConstantTable, FflagsMixin."""

from __future__ import annotations

from pathlib import Path as FsPath

import pytest

from bedrock.declaration.error import LoadError
from bedrock.declaration.path import Path
from bedrock.declaration.specification import Spec
from bedrock.fp.ea.form.compact.immediate import FloatImmediateForm
from bedrock.fp.instruction.fflags import FflagsMixin, check_fflags
from bedrock.fp.size import FloatFormat, FloatSizeMixin, check_fp_sizes
from bedrock.fp.value_table.condition import FloatConditionTable
from bedrock.fp.value_table.constant import FloatConstantTable
from bedrock.instruction import Instruction
from bedrock.instruction.words import FlagEffect
from bedrock.size import Size
from bedrock.specification import load_isa

SPEC_ROOT = FsPath(__file__).resolve().parents[5]


class _IsolatedSpec(Spec):
    pass


def test_fp_extension_models_from_real_isa() -> None:
    isa = load_isa(SPEC_ROOT, include_extensions=True)

    half = isa.require(Path.parse("isa/extensions/FP/SIZE#H"), Size)
    single = isa.require(Path.parse("isa/extensions/FP/SIZE#S"), Size)
    double = isa.require(Path.parse("isa/extensions/FP/SIZE#D"), Size)
    assert isinstance(half, FloatSizeMixin) and half.format is FloatFormat.BINARY16
    assert isinstance(single, FloatSizeMixin) and single.format is FloatFormat.BINARY32
    assert isinstance(double, FloatSizeMixin) and double.format is FloatFormat.BINARY64
    assert FloatFormat.BINARY32.bits == 32
    assert FloatFormat.BINARY64.bias == 1023

    fea_imm = isa.require(Path.parse("isa/extensions/FP/FEA/IMM"), FloatImmediateForm)
    assert fea_imm.YIELDS_VALUE
    assert fea_imm.notations(isa.address_bits) == ("immsf", "immdf")

    fcond = isa.require(Path.parse("isa/extensions/FP/FLOAT_CONDITION"), FloatConditionTable)
    lt_row = fcond.by_name("LT")
    eq_row = fcond.by_name("EQ")
    assert lt_row is not None and [rel.name for rel in fcond.relations(lt_row)] == ["LESS"]
    assert eq_row is not None and [rel.name for rel in fcond.relations(eq_row)] == ["EQUAL"]

    fconst = isa.require(Path.parse("isa/extensions/FP/instructions/FMOVCR/CONSTANT"), FloatConstantTable)
    one_row = fconst.by_name("ONE")
    assert one_row is not None and one_row.s == 0x3F800000 and one_row.d == 0x3FF0000000000000

    fadd = isa.require(Path.parse("isa/extensions/FP/instructions/FADD"), Instruction)
    assert isinstance(fadd, FflagsMixin) and fadd.fflags is not None
    assert fadd.fflags.write["NV"] is FlagEffect.ACCRUED

    base_add = isa.require(Path.parse("isa/instructions/ADD"), Instruction)
    assert not isinstance(base_add, FflagsMixin)

    vfdiv = isa.require(Path.parse("isa/extensions/VECTORFP/instructions/VFDIV"), Instruction)
    assert isinstance(vfdiv, FflagsMixin) and vfdiv.fflags is not None

    check_fflags(isa)


def test_fp_rejects_mismatched_float_size_format() -> None:
    isa = load_isa(SPEC_ROOT, include_extensions=True)
    bad = isa.require(Path.parse("isa/extensions/FP/SIZE#S"), Size)
    assert isinstance(bad, FloatSizeMixin)
    bad_spec = _IsolatedSpec(SPEC_ROOT, Path.parse("isa"))
    bad_spec.entities[bad.path] = bad.model_copy(update={"bytes": 2})
    with pytest.raises(LoadError, match="does not match binary32"):
        check_fp_sizes(bad_spec)

    bad_fcond = isa.require(Path.parse("isa/extensions/FP/FLOAT_CONDITION"), FloatConditionTable).model_copy(
        update={"layout": None}
    )
    with pytest.raises(LoadError, match="requires a bit layout"):
        bad_fcond.check()
