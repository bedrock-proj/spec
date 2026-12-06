from collections.abc import Sequence
from pathlib import Path
from types import UnionType
from typing import Literal, TypeAliasType, Union, get_args, get_origin

import pytest
from pydantic import ValidationError

from bedrock.declaration.main import Declaration, load
from bedrock.fp.declaration.instruction.main import InstructionDeclaration as FpInstructionDeclaration
from bedrock.vector.declaration.instruction.main import InstructionDeclaration as VectorInstructionDeclaration
from bedrock.vectorfp.declaration.instruction.main import InstructionDeclaration
from tests.specification import ISA

VECTORFP = ISA / "extensions/VECTORFP"
FILES = sorted(VECTORFP.glob("instructions/*/instruction.yaml"))


def test_instructions_of_vectorfp() -> None:
    assert len(FILES) == 37


@pytest.mark.parametrize("path", FILES, ids=lambda path: path.parent.name)
def test_every_instruction_reads(path: Path) -> None:
    load(InstructionDeclaration, path)


def test_fflags_take_the_floating_point_words() -> None:
    fflags = load(InstructionDeclaration, VECTORFP / "instructions/VFADD/instruction.yaml").fflags
    assert fflags is not None and fflags.write["NV"] == "accrued"


def test_rejects_an_accuracy_contract() -> None:
    form = {"opcode_space": "isa/opcode_space#SHORT", "encoding": "0", "syntax": "NOP"}
    with pytest.raises(ValidationError):
        InstructionDeclaration.model_validate(
            {"title": "t", "description": "d", "forms": [form], "accuracy_contract": {}}
        )


# VECTORFP writes FP's and VECTOR's keys and words again (a closed class cannot widen what it was closed with). These
# tests walk the instruction's type tree and fail when FP or VECTOR gains a key or word that VECTORFP does not have.
_FRAMES = ("forms", "fixed", "payload")
_PATHS = [(), ("forms",), ("forms", "fixed"), ("forms", "payload")]


def _node(root: type[Declaration], path: Sequence[str]) -> type[Declaration]:
    node = root
    for name in path:
        (item,) = get_args(node.model_fields[name].annotation)
        assert isinstance(item, type) and issubclass(item, Declaration)
        node = item
    return node


def _words(annotation: object) -> frozenset[object]:
    if isinstance(annotation, TypeAliasType):
        return _words(annotation.__value__)
    if get_origin(annotation) is Literal:
        return frozenset(get_args(annotation))
    if get_origin(annotation) in (Union, UnionType):
        return frozenset[object]().union(*(_words(arg) for arg in get_args(annotation)))
    raise AssertionError(f"not a kind word annotation: {annotation!r}")


def _ids(path: Sequence[str]) -> str:
    return ".".join(path) or "instruction"


@pytest.mark.parametrize("path", _PATHS, ids=_ids)
def test_has_exactly_the_keys_of_fp_and_vector(path: Sequence[str]) -> None:
    dependencies = [_node(FpInstructionDeclaration, path), _node(VectorInstructionDeclaration, path)]
    keys = {name for dependency in dependencies for name in dependency.model_fields}
    assert set(_node(InstructionDeclaration, path).model_fields) == keys


@pytest.mark.parametrize("path", _PATHS, ids=_ids)
def test_keys_take_what_fp_and_vector_take(path: Sequence[str]) -> None:
    fields = _node(InstructionDeclaration, path).model_fields
    for dependency in (_node(FpInstructionDeclaration, path), _node(VectorInstructionDeclaration, path)):
        for name, theirs in dependency.model_fields.items():
            if name in _FRAMES or name == "kind":
                continue
            ours = fields[name]
            assert (ours.annotation, ours.is_required(), ours.default) == (
                theirs.annotation,
                theirs.is_required(),
                theirs.default,
            ), f"{_ids(path)}.{name}"


@pytest.mark.parametrize("path", [("forms", "fixed"), ("forms", "payload")], ids=_ids)
def test_kind_takes_the_words_of_fp_and_vector(path: Sequence[str]) -> None:
    def words(root: type[Declaration]) -> frozenset[object]:
        return _words(_node(root, path).model_fields["kind"].annotation)

    assert words(InstructionDeclaration) == words(FpInstructionDeclaration) | words(VectorInstructionDeclaration)
