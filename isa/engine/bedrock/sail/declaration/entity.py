"""The Sail spelling of a declaration's name, and the hand-written Sail beside a declaration."""

from __future__ import annotations

from pathlib import PurePosixPath

from bedrock.declaration.entity import Entity
from bedrock.declaration.specification import Spec

# The keywords of the Sail 0.20.2 lexer (`src/lib/lexer.mll`), which cannot name a Sail identifier.
_KEYWORDS = frozenset(
    {
        "and",
        "as",
        "assert",
        "backwards",
        "bitfield",
        "bitone",
        "bitzero",
        "Bool",
        "by",
        "cast",
        "catch",
        "clause",
        "config",
        "configuration",
        "constant",
        "constraint",
        "dec",
        "default",
        "do",
        "downto",
        "effect",
        "else",
        "end",
        "enum",
        "exit",
        "false",
        "forall",
        "foreach",
        "forwards",
        "from",
        "function",
        "if",
        "impl",
        "import",
        "impure",
        "in",
        "inc",
        "instantiation",
        "Int",
        "internal_assume",
        "internal_plet",
        "internal_return",
        "let",
        "mapping",
        "match",
        "module",
        "monadic",
        "mutual",
        "Nat",
        "newtype",
        "operator",
        "Order",
        "outcome",
        "overload",
        "private",
        "pure",
        "ref",
        "register",
        "repeat",
        "return",
        "scattered",
        "sizeof",
        "struct",
        "termination_measure",
        "then",
        "throw",
        "to",
        "true",
        "try",
        "type",
        "Type",
        "undefined",
        "union",
        "until",
        "val",
        "var",
        "when",
        "while",
        "with",
    }
)


def identifier(name: str) -> str:
    """`name` with each character that a Sail identifier cannot hold written as `_`, and `_` after a keyword."""
    spelled = "".join(ch if ch.isalnum() or ch == "_" else "_" for ch in name)
    if spelled[:1].isdigit():
        spelled = "_" + spelled
    return spelled + "_" if spelled in _KEYWORDS else spelled


def lowercase(name: str) -> str:
    """`name` in lower case as a Sail identifier, the spelling of type, function and parameter names."""
    return identifier(name.lower())


def beside(spec: Spec, source_file: str) -> str | None:
    """The hand-written Sail file beside the declaration file `source_file`, relative to the specification root: the
    file of the same name with `.sail` in place of `.yaml` (U-018, U-071), when it is there.
    """
    found = PurePosixPath(source_file).with_suffix(".sail")
    return found.as_posix() if (spec.root / found).is_file() else None


def declared_beside(spec: Spec, entity: Entity) -> str | None:
    """The hand-written Sail file beside the file that declares `entity`, when it is there."""
    return beside(spec, entity.source_file)
