"""Common LaTeX templating, reference formatting, chapter CLI, and warning-free PDF build (D2, D8)."""

from __future__ import annotations

from bedrock.latex.anchor import anchor
from bedrock.latex.build import CLEAN_SIEVE_OUTPUT, BuildError, build, preview, sieve_log
from bedrock.latex.command import add_document_arguments, select_chapters
from bedrock.latex.environment import escape_tex_text, escape_text, latex_environment
from bedrock.latex.fragment import FRAGMENT_RE, FragmentExpander
from bedrock.latex.reference import REF_RE, ResolvedReference, format_reference, resolve_reference

__all__ = [
    "CLEAN_SIEVE_OUTPUT",
    "FRAGMENT_RE",
    "REF_RE",
    "BuildError",
    "FragmentExpander",
    "ResolvedReference",
    "add_document_arguments",
    "anchor",
    "build",
    "escape_tex_text",
    "escape_text",
    "format_reference",
    "latex_environment",
    "preview",
    "resolve_reference",
    "select_chapters",
    "sieve_log",
]
