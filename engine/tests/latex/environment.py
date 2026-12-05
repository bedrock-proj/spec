"""Unit tests for the Jinja2 LaTeX environment, `TexText`, `Markup`, and `None` rules."""

from __future__ import annotations

from pathlib import Path as FsPath

import pytest
from markupsafe import Markup

from bedrock.declaration.tex_text import TexText
from bedrock.latex.environment import escape_tex_text, escape_text, latex_environment


def test_escape_rules_for_plain_str_and_tex_text() -> None:
    assert escape_text('a_b "x" <y>') == Markup(r"a\_b \textquotedbl{}x\textquotedbl{} \textless{}y\textgreater{}")
    assert escape_tex_text(TexText("flag_0 when $a_i < b_i$ and 100%")) == Markup(r"flag\_0 when $a_i < b_i$ and 100\%")


def test_nested_macro_calls_keep_markup_without_double_escaping(tmp_path: FsPath) -> None:
    (tmp_path / "sample.tex.j2").write_text(
        "<% macro inner(v) %>\\texttt{<< v >>}<% endmacro %>\n"
        "<% macro outer(v) %>[<< inner(v) >>]<% endmacro %>\n"
        "<< outer(val) >>\n",
        encoding="utf-8",
    )
    env = latex_environment([tmp_path])
    rendered = env.get_template("sample.tex.j2").render(val="R0_TMP")
    assert rendered.strip() == r"[\texttt{R0\_TMP}]"


def test_environment_rejects_none_values() -> None:
    env = latex_environment()
    template = env.from_string("<< missing_value >>")
    with pytest.raises(TypeError, match="Cannot render None"):
        template.render(missing_value=None)


def test_anchor_filter_preserves_underscores_without_tex_escaping() -> None:
    env = latex_environment()
    rendered = env.from_string(r"\BedrockAnchor{<< path|anchor >>}").render(path="isa/control_registers/BOOTPC#FIELD_A")
    assert rendered == r"\BedrockAnchor{bedrock:isa/control_registers/BOOTPC:FIELD_A}"
