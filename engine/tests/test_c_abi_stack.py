from __future__ import annotations

from pathlib import Path

import pytest
from c_abi_tree import c_abi_tree
from elf_tree import replace

from bedrock.c_abi.abi import load_c_abi
from bedrock.errors import LoadError


def test_first_argument_inside_a_stack_word(tmp_path: Path) -> None:
    root = c_abi_tree(tmp_path)
    replace(root / "c/abi/stack.yaml", "first_argument: 16", "first_argument: 12")
    with pytest.raises(LoadError, match="first stack argument at 12 is not at a whole stack word"):
        load_c_abi(root)
