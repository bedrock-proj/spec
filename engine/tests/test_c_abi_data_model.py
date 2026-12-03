from __future__ import annotations

from pathlib import Path

import pytest
from c_abi_tree import SPEC, c_abi_tree
from elf_tree import replace

from bedrock.c_abi.abi import load_c_abi
from bedrock.c_abi.data_model import DataModel
from bedrock.errors import LoadError


def test_long_double_is_binary64() -> None:
    model = load_c_abi(SPEC).registry.get("c/abi/DATA_MODEL")
    assert isinstance(model, DataModel)
    layout = model.types["long double"]
    assert (layout.bits, layout.align) == (64, 8)


def test_size_that_is_not_a_multiple_of_the_alignment(tmp_path: Path) -> None:
    root = c_abi_tree(tmp_path)
    replace(root / "c/abi/data_model.yaml", "int: {bits: 32, align: 4}", "int: {bits: 24, align: 4}")
    with pytest.raises(LoadError, match="int"):
        load_c_abi(root)


def test_short_type_names() -> None:
    model = load_c_abi(SPEC).registry.get("c/abi/DATA_MODEL")
    assert isinstance(model, DataModel)
    assert model.abbreviations["u128"] == "unsigned __int128"


def test_short_type_name_that_is_a_type(tmp_path: Path) -> None:
    root = c_abi_tree(tmp_path)
    replace(root / "c/abi/data_model.yaml", '  u32: "unsigned int"', '  int: "unsigned int"')
    with pytest.raises(LoadError, match="abbreviation 'int' is the name of a type"):
        load_c_abi(root)
