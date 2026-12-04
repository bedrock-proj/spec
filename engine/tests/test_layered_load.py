"""Loading a specification on top of another's registry (the ELF ABI, the C ABI) follows the same order as the ISA: its
additions apply and its value tables are checked.
"""

from __future__ import annotations

import textwrap
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import pytest
from conftest import ElfTree

from bedrock.bits.field import BitField
from bedrock.bits.layout import LayoutMixin
from bedrock.c_abi.abi import CAbiSpec
from bedrock.elf.abi import ElfSpec
from bedrock.entity import Entity
from bedrock.errors import LoadError
from bedrock.isa import IsaSpec
from bedrock.loader.context import LoadContext
from bedrock.loader.kind import DeclarationKind
from bedrock.loader.layered import load_layer
from bedrock.value_table.owner import ValueTableOwnerMixin


def test_the_isa_keeps_only_its_own_declarations(spec: IsaSpec, elf_spec: ElfSpec, c_abi_spec: CAbiSpec) -> None:
    assert spec.registry.get("elf/HEADER") is None
    assert elf_spec.registry.get("c/abi/DATA_MODEL") is None
    assert c_abi_spec.registry.get("elf/HEADER") is elf_spec.registry.get("elf/HEADER")
    assert elf_spec.registry.get("isa/registers/SPECIAL/PC") is spec.registry.get("isa/registers/SPECIAL/PC")


def test_an_elf_addition_is_applied(elf_tree: ElfTree) -> None:
    root = elf_tree.root
    (root / "elf/terms/term.yaml").write_text((root / "elf/terms/term.yaml").read_text() + "- added\n")
    (root / "elf/terms/added").mkdir()
    (root / "elf/terms/added/term.yaml").write_text("name: ADDED\naugments: isa/terms/MISSING\n")
    with pytest.raises(LoadError, match="augments isa/terms/MISSING, nothing, not Term"):
        elf_tree.load()


@dataclass(frozen=True)
class Layer:
    path: str = "layer"
    root: str = "layer"


class Word(Entity, LayoutMixin[BitField], ValueTableOwnerMixin):
    description: str


WORD = DeclarationKind[Layer, Word]("word", "word.yaml", Word)
OTHER = DeclarationKind[Layer, Word]("other", "other.yaml", Word)


def _load(root: Path, values: str) -> dict[Any, Any]:
    files = {
        "layer/word.yaml": f"""
            name: WORD
            description: d
            layout: "_a"
            value_tables: [modes]
            fields:
              a: {{name: A, description: a, values: {values}}}
            """,
        "layer/modes.yaml": "name: MODES\nrows:\n  - {name: M0, value: 0, description: m}\n",
        "layer/other.yaml": "name: OTHER\ndescription: d\nvalue_tables: [kinds]\n",
        "layer/kinds.yaml": "name: KINDS\nrows:\n  - {name: K0, value: 0, description: k}\n",
    }
    for relative, body in files.items():
        (root / relative).parent.mkdir(parents=True, exist_ok=True)
        (root / relative).write_text(textwrap.dedent(body))
    return load_layer(LoadContext(root), Layer(), (OTHER, WORD))


def test_a_layered_field_takes_a_value_table_of_its_own_declaration(tmp_path: Path) -> None:
    contents = _load(tmp_path, "layer/WORD/MODES")
    assert contents[WORD].fields.label("a").values.get().path == "layer/WORD/MODES"


def test_a_layered_field_does_not_take_a_value_table_of_another_declaration(tmp_path: Path) -> None:
    with pytest.raises(LoadError, match="layer/OTHER/KINDS is not a value table its declaration lists"):
        _load(tmp_path, "layer/OTHER/KINDS")
