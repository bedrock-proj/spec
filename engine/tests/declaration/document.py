import pathlib
import re
from collections import Counter

import pytest
from ruamel.yaml.error import YAMLError

from bedrock.declaration.document import read_document
from bedrock.declaration.tree.node.collection import CollectionNode
from bedrock.declaration.tree.node.declaration import DeclarationNode
from bedrock.declaration.tree.node.element_list import ElementListMixin
from bedrock.declaration.tree.node.group import GroupNode
from bedrock.declaration.tree.placement import Placement
from bedrock.declaration.tree.root import NodeRoot
from bedrock.declaration.unparsed import Unparsed


class Extensions(CollectionNode):
    addressed = True


class Register(DeclarationNode[Unparsed]):
    file_name = "register.yaml"
    merges = True


class RegisterGroup(ElementListMixin, DeclarationNode[Unparsed]):
    file_name = "group.yaml"
    merges = True
    list_file = "register.yaml"
    element = Register


class RegisterGroups(CollectionNode):
    directory_name = "registers"
    list_file = "register.yaml"
    element = RegisterGroup
    addressed = True


BASE_REGISTERS = {
    "isa/registers/register.yaml": "- GENERAL\n- STATE\n",
    "isa/registers/GENERAL/group.yaml": "title: general-purpose registers\n",
    "isa/registers/GENERAL/register.yaml": "- R0\n",
    "isa/registers/GENERAL/R0/register.yaml": "encoding: 0\n",
    "isa/registers/STATE/group.yaml": "title: state registers\n",
    "isa/registers/STATE/register.yaml": "- FLAGS\n",
    "isa/registers/STATE/FLAGS/register.yaml": "encoding: none\n",
}
SEGMENT_REGISTERS = {
    "isa/registers/register.yaml": "- SEGMENT\n",
    "isa/registers/SEGMENT/group.yaml": "title: segment registers\n",
    "isa/registers/SEGMENT/register.yaml": "- CS\n- GS{n}\n",
    "isa/registers/SEGMENT/CS/register.yaml": "encoding: 0\n",
    "isa/registers/SEGMENT/GS{n}/register.yaml": "array:\n  n:\n    start: 0\n    end: 4\nencoding_base: 3\n",
}
ALL_GROUPS = {"isa/registers/register.yaml": "- GENERAL\n- STATE\n- SEGMENT\n"}
CFI_STATE = {
    "isa/extensions/CFI/registers/register.yaml": "- STATE\n",
    "isa/extensions/CFI/registers/STATE/group.yaml": "title: more state\n",
}


def test_read_document_gives_the_parsed_yaml(tmp_path: pathlib.Path) -> None:
    file = tmp_path / "a.yaml"
    file.write_text("x: [1, 2]\n", encoding="utf-8")
    assert read_document(file) == {"x": [1, 2]}


def test_syntax_error_names_the_file(tmp_path: pathlib.Path) -> None:
    file = tmp_path / "a.yaml"
    file.write_text("x: [1\n", encoding="utf-8")
    with pytest.raises(YAMLError, match=re.escape(f'in "{file}"')):
        read_document(file)


def test_every_file_is_read_once(tmp_path: pathlib.Path, monkeypatch: pytest.MonkeyPatch) -> None:
    for name, text in (BASE_REGISTERS | SEGMENT_REGISTERS | CFI_STATE | ALL_GROUPS).items():
        (tmp_path / name).parent.mkdir(parents=True, exist_ok=True)
        (tmp_path / name).write_text(text)
    isa = GroupNode("isa", NodeRoot())
    reads: Counter[pathlib.Path] = Counter()
    read_text = pathlib.Path.read_text

    def counting(self: pathlib.Path, *args: str, **kwargs: str) -> str:
        reads[self] += 1
        return read_text(self, *args, **kwargs)

    monkeypatch.setattr(pathlib.Path, "read_text", counting)
    RegisterGroups.load_into(Placement(tmp_path / "isa", None, isa.owner), isa)
    cfi = DeclarationNode("CFI", Extensions("extensions", isa))
    RegisterGroups.load_into(Placement(tmp_path / "isa/extensions/CFI", isa, cfi.owner), cfi)
    assert set(reads.values()) == {1}
    assert set(reads) == set(tmp_path.rglob("*.yaml"))
