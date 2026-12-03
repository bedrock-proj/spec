"""The two encoders of an instruction statement agree: the engine's, which the ELF ABI declarations use, and llvm-mc.

Both choose an encoding from the same declarations by the rule of the Encoding chapter's Assembly Length section
(U-279), so a statement that both take gives the same bytes. A statement with a payload that a relocation fills names
the payload by its notation (disp32s), which llvm-mc reads as a symbol whose width the relocation annotation gives
(Assembler Contract of the ELF ABI); the target takes no relocation annotation yet, so the comparison covers the
statements without such a payload.
"""

from __future__ import annotations

import subprocess
from collections.abc import Iterator
from pathlib import Path
from typing import Any

import pytest
from ruamel.yaml import YAML

from bedrock.instruction import Instruction
from bedrock.instruction.assemble import assemble
from bedrock.isa import IsaSpec, load_isa

pytestmark = pytest.mark.llvm

SPEC = Path(__file__).resolve().parents[2]


def _statements(value: Any) -> Iterator[str]:
    """Each statement that an ELF ABI declaration writes in its assembly key."""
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
def isa() -> IsaSpec:
    return load_isa(SPEC)


def _features(isa: IsaSpec) -> str:
    """The LLVM feature of each CPUID field that a form requires: the field's identity (BedrockGenFeatures.td)."""
    fields = {
        field.identity
        for entity in isa.registry
        if isinstance(entity, Instruction)
        for form in entity.forms
        for field in form.requirements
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


def test_both_encoders_give_the_same_bytes(isa: IsaSpec, llvm_build: Path) -> None:
    features = _features(isa)
    compared = [statement for statement in statements() if not assemble(isa.registry, statement).payloads]
    assert compared
    differing = [
        f"{statement}: engine {assemble(isa.registry, statement).data.hex(' ')}, llvm-mc {found.hex(' ')}"
        for statement in compared
        if (found := _llvm_bytes(llvm_build, features, statement)) != assemble(isa.registry, statement).data
    ]
    assert not differing, "\n".join(differing)
