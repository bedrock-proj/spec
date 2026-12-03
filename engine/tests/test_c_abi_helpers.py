from __future__ import annotations

from pathlib import Path

import pytest
from c_abi_tree import SPEC, c_abi_tree
from elf_tree import replace

from bedrock.c_abi.abi import load_c_abi
from bedrock.c_abi.helper import CSignature, Helper, HelperKind, Operator
from bedrock.errors import LoadError


def test_multi3_multiplies_128_bit_integers() -> None:
    helper = load_c_abi(SPEC).registry.get("c/abi/helpers/__multi3")
    assert isinstance(helper, Helper)
    assert helper.kind is HelperKind.INT128
    assert helper.signature == CSignature("i128", ("i128", "i128"))
    assert (helper.replaces.operator, helper.replaces.types) == (Operator.MULTIPLY, ["i128"])


def test_two_helpers_for_one_operation(tmp_path: Path) -> None:
    root = c_abi_tree(tmp_path)
    replace(root / "c/abi/helpers/__divti3/helper.yaml", "operator: divide", "operator: multiply")
    with pytest.raises(LoadError, match="both stand in for multiply"):
        load_c_abi(root)


def test_type_that_the_data_model_lacks(tmp_path: Path) -> None:
    root = c_abi_tree(tmp_path)
    replace(root / "c/abi/helpers/__floattisf/helper.yaml", 'signature: "float(i128)"', 'signature: "f32(i128)"')
    with pytest.raises(LoadError, match="'f32' is not a type of the data model"):
        load_c_abi(root)


def test_short_type_name_comes_from_the_data_model(tmp_path: Path) -> None:
    root = c_abi_tree(tmp_path)
    replace(root / "c/abi/data_model.yaml", '  u32: "unsigned int"\n', "")
    with pytest.raises(LoadError, match="'u32' is not a type of the data model"):
        load_c_abi(root)


def test_signature_that_does_not_parse(tmp_path: Path) -> None:
    root = c_abi_tree(tmp_path)
    replace(root / "c/abi/helpers/__multi3/helper.yaml", '"i128(i128, i128)"', '"i128 i128, i128"')
    with pytest.raises(LoadError, match="__multi3"):
        load_c_abi(root)


def test_addtf3_adds_binary128_values() -> None:
    helper = load_c_abi(SPEC).registry.get("c/abi/helpers/__addtf3")
    assert isinstance(helper, Helper)
    assert helper.kind is HelperKind.BINARY128
    assert helper.signature == CSignature("_Float128", ("_Float128", "_Float128"))
    assert helper.replaces.operator is Operator.ADD
