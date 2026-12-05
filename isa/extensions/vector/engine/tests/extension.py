"""Unit tests for VECTOR extension models (`MaxVlen`, `WIDTH_RULES`, VEA updates, gather/scatter operands)."""

from __future__ import annotations

from pathlib import Path as FsPath

import pytest
from pydantic import ValidationError

from bedrock.declaration.error import LoadError
from bedrock.declaration.path import Path
from bedrock.ea.profile import Profile
from bedrock.instruction import Instruction
from bedrock.instruction.operand import Place
from bedrock.register.group import RegisterGroup
from bedrock.specification import load_isa
from bedrock.vector.ea.update.elements import ElementsUpdate
from bedrock.vector.ea.update.length import LengthUpdate
from bedrock.vector.instruction.operand.address import AddressOperand
from bedrock.vector.instruction.operand.displacement import DisplacementOperand
from bedrock.vector.max_vlen import MaxVlen
from bedrock.vector.register.width import WIDTH_RULES

SPEC_ROOT = FsPath(__file__).resolve().parents[5]


def test_vector_extension_models_from_real_isa() -> None:
    isa = load_isa(SPEC_ROOT, include_extensions=True)

    max_vlen = isa.require(Path.parse("isa/extensions/VECTOR/MAX_VLEN"), MaxVlen)
    assert max_vlen.values(isa) == (64, 128, 256, 512, 1024, 2048)

    v_group = isa.require(Path.parse("isa/extensions/VECTOR/registers/VECTOR"), RegisterGroup)
    p_group = isa.require(Path.parse("isa/extensions/VECTOR/registers/PREDICATE"), RegisterGroup)
    assert v_group.rule is WIDTH_RULES["MAX_VLEN"]
    assert p_group.rule is WIDTH_RULES["MAX_VLEN/8"]
    assert v_group.rule.bits(256) == 256
    assert p_group.rule.bits(256) == 32
    assert WIDTH_RULES["MAX_VLEN"].symbol_value(256) == 32

    vea = isa.require(Path.parse("isa/extensions/VECTOR/VEA"), Profile)
    assert isinstance(vea.update.base, LengthUpdate)
    assert isinstance(vea.update.index, ElementsUpdate)

    vgather = isa.require(Path.parse("isa/extensions/VECTOR/instructions/VGATHER"), Instruction)
    disp_form = vgather.forms[-1]
    addr_op = disp_form.operand("address")
    disp_op = disp_form.operand("disp")
    assert isinstance(addr_op, AddressOperand) and addr_op.place is Place.FIXED
    assert isinstance(disp_op, DisplacementOperand) and disp_op.place is Place.PAYLOAD
    assert addr_op.displacement is not None and addr_op.displacement.target is disp_op


def test_vector_address_operand_rejects_invalid_combinations() -> None:
    with pytest.raises(ValidationError, match="stride requires base and forbids index"):
        AddressOperand.model_validate({"name": "addr", "kind": "address", "stride": "stride", "width": "isa/SIZE#Q"})

    with pytest.raises(ValidationError, match="displacement requires scaled index"):
        AddressOperand.model_validate(
            {
                "name": "addr",
                "kind": "address",
                "base": "base",
                "index": "index",
                "displacement": "disp",
                "width": "isa/SIZE#Q",
            }
        )

    bad = AddressOperand.model_validate(
        {"name": "addr", "kind": "address", "base": "missing_base", "width": "isa/SIZE#Q"}
    )
    with pytest.raises(LoadError, match="must reference a RegisterOperand"):
        bad.check_in_form({}, "test.vgather")
