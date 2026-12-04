from __future__ import annotations

import pytest
from conftest import CAbiTree, replace

from bedrock.c_abi.abi import CAbiSpec
from bedrock.c_abi.data_model import DataModel
from bedrock.errors import LoadError


def test_long_double_is_binary64(c_abi_spec: CAbiSpec) -> None:
    model = c_abi_spec.registry.get("c/abi/DATA_MODEL")
    assert isinstance(model, DataModel)
    layout = model.types["long double"]
    assert (layout.bits, layout.align) == (64, 8)


def test_size_that_is_not_a_multiple_of_the_alignment(c_abi_tree: CAbiTree) -> None:
    root = c_abi_tree.root
    replace(root / "c/abi/data_model.yaml", "int: {bits: 32, align: 4}", "int: {bits: 24, align: 4}")
    with pytest.raises(LoadError, match="int"):
        c_abi_tree.load()


def test_short_type_names(c_abi_spec: CAbiSpec) -> None:
    model = c_abi_spec.registry.get("c/abi/DATA_MODEL")
    assert isinstance(model, DataModel)
    assert model.abbreviations["u128"] == "unsigned __int128"


def test_short_type_name_that_is_a_type(c_abi_tree: CAbiTree) -> None:
    root = c_abi_tree.root
    replace(root / "c/abi/data_model.yaml", '  u32: "unsigned int"', '  int: "unsigned int"')
    with pytest.raises(LoadError, match="abbreviation 'int' is the name of a type"):
        c_abi_tree.load()
