"""The assembly examples of the C ABI document assemble with llvm-mc in the current grammar."""

from __future__ import annotations

import subprocess
from pathlib import Path

import pytest
from c_abi_tree import SPEC

from bedrock.c_abi.abi import CAbi
from bedrock.c_abi.document import examples_directory

pytestmark = pytest.mark.llvm

EXAMPLES = sorted(examples_directory(SPEC, CAbi()).glob("*.s"))


def test_there_are_examples() -> None:
    assert [example.name for example in EXAMPLES] == ["non_leaf.s", "scalar_leaf.s"]


@pytest.mark.parametrize("example", EXAMPLES, ids=lambda example: example.stem)
def test_example_assembles(example: Path, llvm_build: Path) -> None:
    run = subprocess.run(
        [llvm_build / "bin/llvm-mc", "--triple=bedrock", "-filetype=null", example],
        capture_output=True,
        text=True,
        check=False,
    )
    assert run.returncode == 0, run.stderr
    assert run.stderr == ""
