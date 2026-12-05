"""Document PDF build and `texlogsieve` log verification (D2, D16)."""

from __future__ import annotations

import os
import subprocess
from pathlib import Path as FsPath

CLEAN_SIEVE_OUTPUT = "No important messages to show"


class BuildError(RuntimeError):
    """Raised when LaTeX compilation fails or `texlogsieve` reports warnings."""


def _tex_env(style: FsPath) -> dict[str, str]:
    # Non-recursive `{style}:` so `bedrock-reference/<mod>` resolves under `style/`,
    # while external packages like `caption` resolve from TeX Live rather than `style/bedrock-reference/caption.sty`.
    return {**os.environ, "TEXINPUTS": f"{style.resolve()}:"}


def sieve_log(log: FsPath, style: FsPath) -> str:
    """Filter `log` with `texlogsieve` (`style/texlogsieverc`) and fail on any remaining message."""
    if not log.is_file():
        raise BuildError(f"LaTeX log file does not exist: {log}")
    result = subprocess.run(
        ["texlogsieve", log.name],
        cwd=log.parent,
        env=_tex_env(style),
        capture_output=True,
        encoding="utf-8",
        errors="replace",
        check=False,
    )
    output = result.stdout.strip()
    if result.returncode != 0 or output != CLEAN_SIEVE_OUTPUT:
        details = output or result.stderr.strip() or f"exit status {result.returncode}"
        raise BuildError(f"LaTeX log check failed for {log}:\n{details}")
    return output


def build(main: FsPath, style: FsPath) -> FsPath:
    """Compile `main` with `latexmk` and enforce zero filtered warnings via `texlogsieve`."""
    resolved_main = main.resolve()
    resolved_style = style.resolve()
    result = subprocess.run(
        ["latexmk", "-pdf", "-interaction=nonstopmode", "-halt-on-error", resolved_main.name],
        cwd=resolved_main.parent,
        env=_tex_env(resolved_style),
        capture_output=True,
        encoding="utf-8",
        errors="replace",
        check=False,
    )
    log = resolved_main.with_suffix(".log")
    if result.returncode != 0:
        details = result.stderr.strip() or result.stdout.strip()
        raise BuildError(f"latexmk failed for {resolved_main}; see {log}\n{details}")
    sieve_log(log, resolved_style)
    return resolved_main.with_suffix(".pdf")


def preview(main: FsPath, style: FsPath) -> FsPath:
    """Run a single `pdflatex` pass for chapter previews, skipping multi-pass warning checks."""
    resolved_main = main.resolve()
    resolved_style = style.resolve()
    for suffix in (".aux", ".toc", ".lof", ".lot", ".out"):
        resolved_main.with_suffix(suffix).unlink(missing_ok=True)
    result = subprocess.run(
        ["pdflatex", "-interaction=nonstopmode", "-halt-on-error", resolved_main.name],
        cwd=resolved_main.parent,
        env=_tex_env(resolved_style),
        capture_output=True,
        encoding="utf-8",
        errors="replace",
        check=False,
    )
    if result.returncode != 0:
        log = resolved_main.with_suffix(".log")
        details = result.stderr.strip() or result.stdout.strip()
        raise BuildError(f"pdflatex failed for {resolved_main}; see {log}\n{details}")
    return resolved_main.with_suffix(".pdf")
