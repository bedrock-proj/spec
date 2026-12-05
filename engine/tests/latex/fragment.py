"""Unit tests for `FragmentExpander` resolving `\\BedrockFragment` and `\\BedrockRef`."""

from __future__ import annotations

from pathlib import Path as FsPath

import pytest

from bedrock.declaration.entity import Entity
from bedrock.declaration.error import LoadError
from bedrock.declaration.path import Path
from bedrock.declaration.prose import ProseRef
from bedrock.declaration.specification import Spec
from bedrock.latex.environment import latex_environment
from bedrock.latex.fragment import FragmentExpander
from bedrock.template import TemplateResolver


class _DummySpec(Spec):
    pass


class _DummyItem(Entity):
    @property
    def is_architectural_name(self) -> bool:
        return True


def test_fragment_expander_expands_refs_and_macros(tmp_path: FsPath) -> None:
    spec_root = tmp_path / "spec"
    tmpl_root = tmp_path / "templates"
    tmpl_root.mkdir(parents=True)
    prose_file = spec_root / "isa/items/FOO/details.tex"
    prose_file.parent.mkdir(parents=True)
    prose_file.write_text(
        r"See \BedrockRef{isa/items/FOO} and \BedrockFragment{isa/items/FOO}{summary}.",
        encoding="utf-8",
    )

    tmpl_file = tmpl_root / "__init__.tex.j2"
    tmpl_file.parent.mkdir(parents=True, exist_ok=True)
    tmpl_file.write_text(
        "<% macro summary(item) %>\\BedrockDeclCode{<< item.name >>}<% endmacro %>\n",
        encoding="utf-8",
    )

    spec = _DummySpec(spec_root, Path.parse("isa"))
    item = _DummyItem(name="FOO_BAR", prose=("details.tex",))
    item.bind_location(
        Path.parse("isa/items/FOO"),
        "isa/items/FOO/item.yaml",
        Path.parse("isa"),
        (ProseRef(name="details", file=prose_file),),
    )
    spec.register(item)

    resolver = TemplateResolver(latex_environment(), [(_DummyItem.__module__, tmpl_root)])
    expander = FragmentExpander(spec, resolver)

    outputs = expander.render_prose(item)
    assert outputs == (
        r"See \BedrockDeclCodeLink{bedrock:isa/items/FOO}{FOO\_BAR} and \BedrockDeclCode{FOO\_BAR}.",
    )

    with pytest.raises(LoadError, match="no macro 'missing'"):
        expander.expand(r"\BedrockFragment{isa/items/FOO}{missing}", "test.tex")
