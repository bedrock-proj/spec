"""LaTeX style package builds (14 1:1 tests) and `texlogsieve` warning failure tests (D14, D16)."""

from __future__ import annotations

import shutil
from pathlib import Path as FsPath

import pytest

from bedrock.latex.build import BuildError, build, preview

SPEC_ROOT = FsPath(__file__).resolve().parents[3]
STYLE_DIR = SPEC_ROOT / "style"
STYLE_MODULES_DIR = STYLE_DIR / "bedrock-reference"
STYLE_TESTS_DIR = STYLE_DIR / "tests/bedrock-reference"

STYLE_TEST_NAMES = sorted(path.stem for path in STYLE_TESTS_DIR.glob("*.tex"))


def test_style_tests_match_style_modules_one_to_one() -> None:
    module_names = sorted(path.stem for path in STYLE_MODULES_DIR.glob("*.sty"))
    assert STYLE_TEST_NAMES == module_names
    assert len(module_names) == 14


@pytest.mark.parametrize("name", STYLE_TEST_NAMES)
def test_style_module_document_builds_without_warnings(name: str, tmp_path: FsPath) -> None:
    source = STYLE_TESTS_DIR / f"{name}.tex"
    target = tmp_path / f"{name}.tex"
    shutil.copy2(source, target)

    pdf = build(target, STYLE_DIR)
    assert pdf.is_file()
    assert pdf.stat().st_size > 0


@pytest.mark.parametrize(
    ("kind", "body"),
    [
        ("undefined_reference", r"Undefined link: \ref{sec:does-not-exist}."),
        ("overfull_box", r"\noindent\rule{7.2in}{1pt}"),
        ("underfull_box", r"\hbox to 4in{a b}"),
        ("missing_character", r"Unmapped glyph: {\fontencoding{OT1}\selectfont\char255}"),
        ("package_warning", r"Body text.\makeatletter\PackageWarning{testpkg}{deliberate warning}\makeatother"),
    ],
)
def test_build_fails_on_every_warning_category(kind: str, body: str, tmp_path: FsPath) -> None:
    tex = tmp_path / f"{kind}.tex"
    tex.write_text(
        "\\documentclass[10pt,twoside]{article}\n"
        "\\usepackage{bedrock-reference}\n"
        "\\begin{document}\n"
        f"{body}\n"
        "\\end{document}\n",
        encoding="utf-8",
    )

    with pytest.raises(BuildError, match="LaTeX log check failed"):
        build(tex, STYLE_DIR)


def test_preview_builds_single_pass_with_unresolved_reference(tmp_path: FsPath) -> None:
    tex = tmp_path / "preview.tex"
    tex.write_text(
        "\\documentclass[10pt,twoside]{article}\n"
        "\\usepackage{bedrock-reference}\n"
        "\\begin{document}\n"
        "Forward ref \\ref{sec:later}.\n"
        "\\section{Later}\\label{sec:later}\n"
        "\\end{document}\n",
        encoding="utf-8",
    )

    pdf = preview(tex, STYLE_DIR)
    assert pdf.is_file()
    assert pdf.stat().st_size > 0
