from __future__ import annotations

import pytest
from conftest import CAbiTree, replace

from bedrock.errors import LoadError


def test_first_argument_inside_a_stack_word(c_abi_tree: CAbiTree) -> None:
    root = c_abi_tree.root
    replace(root / "c/abi/stack.yaml", "first_argument: 16", "first_argument: 12")
    with pytest.raises(LoadError, match="first stack argument at 12 is not at a whole stack word"):
        c_abi_tree.load()
