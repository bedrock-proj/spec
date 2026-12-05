"""Unit tests for MRO-based Jinja2 template and fragment macro resolution."""

from __future__ import annotations

from pathlib import Path

import pytest
from jinja2 import Environment

from bedrock.declaration.collection import Collection
from bedrock.declaration.entity import Entity
from bedrock.declaration.key.name import Name
from bedrock.declaration.path import Path as DeclPath
from bedrock.template import TemplateError, TemplateResolver


class _BaseItem(Entity):
    __module__ = "bedrock.item.group"


class _ExtendedItem(_BaseItem):
    __module__ = "bedrock.ext.special"


def _latex_env() -> Environment:
    return Environment(
        block_start_string="<%",
        block_end_string="%>",
        variable_start_string="<<",
        variable_end_string=">>",
        comment_start_string="<#",
        comment_end_string="#>",
    )


def test_resolver_walks_mro_and_collection_element_type(tmp_path: Path) -> None:
    base_root = tmp_path / "base"
    ext_root = tmp_path / "ext"
    (base_root / "item").mkdir(parents=True)
    (ext_root).mkdir(parents=True)

    (base_root / "item/group.tex.j2").write_text(
        "<% macro summary(obj) %>base:<< obj.name >><% endmacro %>\n",
        encoding="utf-8",
    )
    (ext_root / "special.tex.j2").write_text(
        "<% macro extra(obj) %>ext:<< obj.name >><% endmacro %>\n",
        encoding="utf-8",
    )

    resolver = TemplateResolver(
        _latex_env(),
        [("bedrock.ext", ext_root), ("bedrock", base_root)],
    )
    item = _ExtendedItem(name="ALPHA")

    assert resolver.resolve(item, "extra")(item) == "ext:ALPHA"
    assert resolver.resolve(item, "summary")(item) == "base:ALPHA"

    coll: Collection[Name, _ExtendedItem] = Collection(DeclPath.parse("isa/items"), _ExtendedItem)
    assert resolver.resolve(coll, "summary")(item) == "base:ALPHA"


def test_resolver_errors_on_missing_or_ambiguous_macro(tmp_path: Path) -> None:
    base_root = tmp_path / "base"
    ext_root = tmp_path / "ext"
    (base_root / "item").mkdir(parents=True)
    ext_root.mkdir(parents=True)

    (base_root / "item/group.tex.j2").write_text(
        "<% macro dup(obj) %>a<% endmacro %>\n",
        encoding="utf-8",
    )
    (ext_root / "special.tex.j2").write_text(
        "<% macro dup(obj) %>b<% endmacro %>\n",
        encoding="utf-8",
    )

    resolver = TemplateResolver(_latex_env(), [("bedrock.ext", ext_root), ("bedrock", base_root)])
    item = _ExtendedItem(name="ALPHA")

    with pytest.raises(TemplateError, match="no macro 'missing'"):
        resolver.resolve(item, "missing")
    with pytest.raises(TemplateError, match="ambiguous macro 'dup'"):
        resolver.resolve(item, "dup")


def test_resolver_cross_root_import_and_resolve_all(tmp_path: Path) -> None:
    base_root = tmp_path / "base"
    ext_root = tmp_path / "ext"
    (base_root / "item").mkdir(parents=True)
    ext_root.mkdir(parents=True)

    (base_root / "item/group.tex.j2").write_text(
        "<% macro helper(val) %>[<< val >>]<% endmacro %>\n<% macro hook(obj) %>base:<< obj.name >><% endmacro %>\n",
        encoding="utf-8",
    )
    (ext_root / "special.tex.j2").write_text(
        '<% from "item/group.tex.j2" import helper %>\n'
        "<% macro show(obj) %><< helper(obj.name) >><% endmacro %>\n"
        "<% macro hook(obj) %>ext:<< obj.name >><% endmacro %>\n",
        encoding="utf-8",
    )

    resolver = TemplateResolver(_latex_env(), [("bedrock.ext", ext_root), ("bedrock", base_root)])
    item = _ExtendedItem(name="ALPHA")

    assert resolver.resolve(item, "show")(item) == "[ALPHA]"
    assert [m(item) for m in resolver.resolve_all(item, "hook")] == ["ext:ALPHA", "base:ALPHA"]
    assert resolver.resolve_all(item, "absent") == ()
