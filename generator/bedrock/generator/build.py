"""Builds a written document into a PDF with latexmk and the shared style."""

from __future__ import annotations

import os
import re
import subprocess
from pathlib import Path

# Log lines of the last LaTeX run that mark a defect in the output. Underfull boxes are a typesetting-quality notice
# and are not among them.
DEFECT = re.compile(
    r"^(?:Overfull \\[hv]box|LaTeX(?: Font)? Warning:|(?:Package|Class) \S+ Warning:|pdfTeX warning)", re.MULTILINE
)


def build(main: Path, style: Path) -> Path:
    """Runs latexmk beside main.tex; style is the directory of bedrock-reference.sty. Returns the PDF.

    A warning in the log of the last run (DEFECT) fails the build like a LaTeX error.
    """
    environment = {**os.environ, "TEXINPUTS": f"{style}//:"}
    result = subprocess.run(
        ["latexmk", "-pdf", "-interaction=nonstopmode", "-halt-on-error", main.name],
        cwd=main.parent,
        env=environment,
        capture_output=True,
        text=True,
        check=False,
    )
    log = main.with_suffix(".log")
    if result.returncode != 0:
        raise RuntimeError(f"latexmk failed; see {log}")
    found = defects(log.read_text(errors="replace"))
    if found:
        raise RuntimeError(f"{len(found)} LaTeX warnings in {log}:\n" + "\n".join(found))
    return main.with_suffix(".pdf")


def preview(main: Path, style: Path) -> Path:
    """One pdflatex run beside main.tex, for a look at part of a document: references to other chapters, the table
    of contents and the warnings are left as they come out. Returns the PDF.

    The files a run writes for the next one go first, so the lists do not show what an earlier preview held.
    """
    for suffix in (".aux", ".toc", ".lof", ".lot", ".out"):
        main.with_suffix(suffix).unlink(missing_ok=True)
    environment = {**os.environ, "TEXINPUTS": f"{style}//:"}
    result = subprocess.run(
        ["pdflatex", "-interaction=nonstopmode", "-halt-on-error", main.name],
        cwd=main.parent,
        env=environment,
        capture_output=True,
        text=True,
        check=False,
    )
    if result.returncode != 0:
        raise RuntimeError(f"pdflatex failed; see {main.with_suffix('.log')}")
    return main.with_suffix(".pdf")


def defects(log: str) -> list[str]:
    """Each DEFECT line of a LaTeX log with the line after it, which holds the rest of a wrapped message."""
    lines = log.splitlines()
    return [" ".join(lines[index : index + 2]).strip() for index, line in enumerate(lines) if DEFECT.match(line)]
