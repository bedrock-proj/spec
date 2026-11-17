"""Builds a written document into a PDF with latexmk and the shared style."""

from __future__ import annotations

import os
import subprocess
from pathlib import Path


def build(main: Path, style: Path) -> Path:
    """Runs latexmk beside main.tex; style is the directory of bedrock-reference.sty. Returns the PDF."""
    environment = {**os.environ, "TEXINPUTS": f"{style}//:"}
    result = subprocess.run(
        ["latexmk", "-pdf", "-interaction=nonstopmode", "-halt-on-error", main.name],
        cwd=main.parent,
        env=environment,
        capture_output=True,
        text=True,
        check=False,
    )
    if result.returncode != 0:
        raise RuntimeError(f"latexmk failed; see {main.with_suffix('.log')}")
    return main.with_suffix(".pdf")
