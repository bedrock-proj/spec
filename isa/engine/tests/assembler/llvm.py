"""Parity test verifying engine assembler output agrees with `llvm-mc` on symbol-free ELF ABI statements."""

from __future__ import annotations

import subprocess
from collections.abc import Iterator
from pathlib import Path
from typing import Any

import pytest
from ruamel.yaml import YAML

from bedrock.assembler import Assembler
from bedrock.specification import Isa, load_isa

pytestmark = pytest.mark.llvm

SPEC = Path(__file__).resolve().parents[4]


def _statements(value: Any) -> Iterator[str]:
    if isinstance(value, dict):
        for key, item in value.items():
            if key == "assembly" and isinstance(item, str):
                yield item
            else:
                yield from _statements(item)
    elif isinstance(value, list):
        for item in value:
            yield from _statements(item)


def statements() -> list[str]:
    yaml = YAML(typ="safe")
    found = {text for path in sorted((SPEC / "elf").rglob("*.yaml")) for text in _statements(yaml.load(path))}
    return sorted(found)


@pytest.fixture(scope="module")
def isa() -> Isa:
    return load_isa(SPEC, include_extensions=True)


def _features(isa: Isa) -> str:
    fields = {
        field.identity
        for entity in isa.instructions()
        for form in entity.forms
        for field in form.all_required_cpuid(isa.unit_of(entity), entity.required_cpuid)
    }
    return ",".join("+" + identity.lower().replace("_", "-") for identity in sorted(fields))


def _llvm_bytes(build: Path, features: str, statement: str) -> bytes:
    run = subprocess.run(
        [build / "bin/llvm-mc", "--triple=bedrock", f"-mattr={features}", "-show-encoding"],
        input=statement + "\n",
        capture_output=True,
        text=True,
        check=False,
    )
    assert run.returncode == 0 and not run.stderr, f"{statement}: {run.stderr}"
    (encoding,) = [line.split("encoding: [")[1] for line in run.stdout.splitlines() if "encoding: [" in line]
    return bytes(int(byte, 16) for byte in encoding.rstrip("]").split(","))


def test_both_encoders_give_the_same_bytes(isa: Isa, llvm_build: Path) -> None:
    features = _features(isa)
    assembler = Assembler(isa)
    compared = [statement for statement in statements() if not assembler.symbols(statement)]
    assert compared
    differing = [
        f"{statement}: engine {assembler.assemble(statement).data.hex(' ')}, llvm-mc {found.hex(' ')}"
        for statement in compared
        if (found := _llvm_bytes(llvm_build, features, statement)) != assembler.assemble(statement).data
    ]
    assert not differing, "\n".join(differing)
