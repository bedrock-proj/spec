"""The LaTeX log check: warnings that mark a defect fail the build, underfull boxes do not."""

from __future__ import annotations

from bedrock.generator.build import defects

LOG = """\
Underfull \\hbox (badness 10000) in paragraph at lines 10--12
[]\\T1/phv/m/n/10 text
Overfull \\hbox (6.45413pt too wide) in alignment at lines 20--20
[]
LaTeX Warning: Reference `x' on page 3 undefined on input line 40.

Package hyperref Warning: Token not allowed in a PDF string (Unicode):
(hyperref)                removing `math shift' on input line 50.
LaTeX Font Warning: Font shape `T1/phv/b/sc' undefined
"""


def test_defects_name_each_warning_but_underfull_boxes() -> None:
    found = defects(LOG)
    assert [line.split(" ", 2)[:2] for line in found] == [
        ["Overfull", "\\hbox"],
        ["LaTeX", "Warning:"],
        ["Package", "hyperref"],
        ["LaTeX", "Font"],
    ]
    assert found[2].endswith("removing `math shift' on input line 50.")


def test_a_clean_log_has_no_defects() -> None:
    assert defects("This is pdfTeX\nOutput written on main.pdf (3 pages).\n") == []
