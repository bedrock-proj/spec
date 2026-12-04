from __future__ import annotations

import pytest
from conftest import CAbiTree, replace

from bedrock.c_abi.abi import CAbiSpec
from bedrock.c_abi.helper import CSignature, Helper, HelperKind, Operator
from bedrock.errors import LoadError


def test_multi3_multiplies_128_bit_integers(c_abi_spec: CAbiSpec) -> None:
    helper = c_abi_spec.registry.get("c/abi/helpers/__multi3")
    assert isinstance(helper, Helper)
    assert helper.kind is HelperKind.INT128
    assert helper.signature == CSignature("i128", ("i128", "i128"))
    assert (helper.replaces.operator, helper.replaces.types) == (Operator.MULTIPLY, ["i128"])


def test_two_helpers_for_one_operation(c_abi_tree: CAbiTree) -> None:
    root = c_abi_tree.root
    replace(root / "c/abi/helpers/__divti3/helper.yaml", "operator: divide", "operator: multiply")
    with pytest.raises(LoadError, match="both stand in for multiply"):
        c_abi_tree.load()


def test_type_that_the_data_model_lacks(c_abi_tree: CAbiTree) -> None:
    root = c_abi_tree.root
    replace(root / "c/abi/helpers/__floattisf/helper.yaml", 'signature: "float(i128)"', 'signature: "f32(i128)"')
    with pytest.raises(LoadError, match="'f32' is not a type of the data model"):
        c_abi_tree.load()


def test_short_type_name_comes_from_the_data_model(c_abi_tree: CAbiTree) -> None:
    root = c_abi_tree.root
    replace(root / "c/abi/data_model.yaml", '  u32: "unsigned int"\n', "")
    with pytest.raises(LoadError, match="'u32' is not a type of the data model"):
        c_abi_tree.load()


def test_signature_that_does_not_parse(c_abi_tree: CAbiTree) -> None:
    root = c_abi_tree.root
    replace(root / "c/abi/helpers/__multi3/helper.yaml", '"i128(i128, i128)"', '"i128 i128, i128"')
    with pytest.raises(LoadError, match="__multi3"):
        c_abi_tree.load()


def test_addtf3_adds_binary128_values(c_abi_spec: CAbiSpec) -> None:
    helper = c_abi_spec.registry.get("c/abi/helpers/__addtf3")
    assert isinstance(helper, Helper)
    assert helper.kind is HelperKind.BINARY128
    assert helper.signature == CSignature("_Float128", ("_Float128", "_Float128"))
    assert helper.replaces.operator is Operator.ADD
