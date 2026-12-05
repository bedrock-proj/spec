"""Lark parser and typed syntax AST for Assembler Source Grammar lines (`statement.lark`, D9, D16)."""

from __future__ import annotations

import re
from dataclasses import dataclass
from pathlib import Path as FsPath
from typing import Any

from lark import Lark, Token, Transformer
from lark.exceptions import LarkError

_GRAMMAR_PATH = FsPath(__file__).with_name("statement.lark")
_PARSER = Lark.open(str(_GRAMMAR_PATH), parser="earley", lexer="dynamic")
_MNEMONIC_RE = re.compile(r"^[A-Za-z][A-Za-z0-9]*(?:\.[A-Za-z0-9]+)*(?:/[A-Za-z0-9_]+)?$")
_UNESCAPE_RE = re.compile(r"\\([`\\])")


@dataclass(frozen=True)
class PunctToken:
    """Punctuation delimiter or operator inside an expression or address."""

    text: str


@dataclass(frozen=True)
class IntToken:
    """Integer literal parsed from decimal, `0x` hexadecimal, or `0b` binary syntax."""

    value: int
    raw: str


@dataclass(frozen=True)
class NameToken:
    """Unquoted bare identifier (register name or bare symbol without relocation)."""

    name: str


@dataclass(frozen=True)
class SymbolToken:
    """Symbol reference (`bare` or `` `quoted` ``) with optional `@relocation` annotation."""

    name: str
    relocation: str | None
    quoted: bool
    raw: str


type SyntaxToken = PunctToken | IntToken | NameToken | SymbolToken


@dataclass(frozen=True)
class ExpressionSyntax:
    """Sign-and-term sum/difference expression operand."""

    tokens: tuple[SyntaxToken, ...]


@dataclass(frozen=True)
class AddressSyntax:
    """Bracketed EA or scatter/gather address operand tokenized from `[` through `]`."""

    tokens: tuple[SyntaxToken, ...]


@dataclass(frozen=True)
class FloatLiteral:
    """Floating-point constant or `!` marked bit-pattern literal."""

    text: str


@dataclass(frozen=True)
class NestedStatement:
    """Parenthesized nested instruction statement (`REPcc` body)."""

    statement: Statement


type OperandSyntax = ExpressionSyntax | AddressSyntax | FloatLiteral | NestedStatement


@dataclass(frozen=True)
class Statement:
    """Parsed instruction statement (`LEN n, MNEMONIC op1, op2`)."""

    requested: int | None
    spelling: str
    operands: tuple[OperandSyntax, ...]


@dataclass(frozen=True)
class Directive:
    """Assembler directive starting with a leading-dot bare name."""

    name: str
    rest: str


@dataclass(frozen=True)
class SourceLine:
    """Parsed assembler source line with optional labels and body (`Statement` or `Directive`)."""

    labels: tuple[SymbolToken, ...]
    body: Statement | Directive | None


def _unescape_quoted(inner: str) -> str:
    return _UNESCAPE_RE.sub(r"\1", inner)


def _quoted_symbol(raw: str, relocation: str | None = None) -> SymbolToken:
    if relocation is None:
        inner = raw[1:-1]
    else:
        split = raw.rfind("@")
        inner = raw[1 : split - 1]
    return SymbolToken(name=_unescape_quoted(inner), relocation=relocation, quoted=True, raw=raw)


def _token_to_syntax(tok: Token) -> SyntaxToken:
    if tok.type == "INTEGER":
        return IntToken(value=int(tok.value, 0), raw=tok.value)
    if tok.type in ("BARE_NAME", "DOT_NAME", "DIRECTIVE_NAME"):
        return NameToken(name=tok.value)
    if tok.type == "QUOTED_NAME":
        return _quoted_symbol(tok.value)
    if tok.type == "QUOTED_SYMBOL":
        reloc = tok.value.rsplit("@", 1)[1]
        return _quoted_symbol(tok.value, relocation=reloc)
    if tok.type == "BARE_SYMBOL":
        name, reloc = tok.value.split("@", 1)
        return SymbolToken(name=name, relocation=reloc, quoted=False, raw=tok.value)
    return PunctToken(tok.value)


def _flatten(node: object) -> list[SyntaxToken]:
    if isinstance(node, (PunctToken, IntToken, NameToken, SymbolToken)):
        return [node]
    if isinstance(node, Token):
        return [_token_to_syntax(node)]
    if isinstance(node, (list, tuple)):
        out: list[SyntaxToken] = []
        for item in node:
            out.extend(_flatten(item))
        return out
    raise TypeError(f"unexpected syntax node {node!r}")


class _ToAst(Transformer[Token, SourceLine]):
    def start(self, items: list[Any]) -> SourceLine:
        assert len(items) == 1 and isinstance(items[0], SourceLine)
        return items[0]

    def line(self, items: list[Any]) -> SourceLine:
        labels: list[SymbolToken] = []
        body: Statement | Directive | None = None
        for item in items:
            if isinstance(item, SymbolToken):
                labels.append(item)
            elif isinstance(item, (Statement, Directive)):
                body = item
        return SourceLine(labels=tuple(labels), body=body)

    def label(self, items: list[Any]) -> SymbolToken:
        tok = items[0]
        assert isinstance(tok, Token)
        if tok.type == "QUOTED_NAME":
            return _quoted_symbol(tok.value)
        return SymbolToken(name=tok.value, relocation=None, quoted=False, raw=tok.value)

    def directive_text(self, items: list[Any]) -> str:
        tok = items[0]
        assert isinstance(tok, Token)
        return str(tok.value).strip()

    def directive(self, items: list[Any]) -> Directive:
        name = str(items[0])
        rest = str(items[1]) if len(items) > 1 else ""
        return Directive(name=name, rest=rest)

    def length_prefix(self, items: list[Any]) -> int:
        tok = items[1]
        assert isinstance(tok, Token)
        return int(tok.value, 0)

    def mnemonic(self, items: list[Any]) -> str:
        text = str(items[0])
        if _MNEMONIC_RE.fullmatch(text) is None:
            raise ValueError(f"invalid instruction mnemonic {text!r}")
        return text.upper()

    def operand_list(self, items: list[Any]) -> tuple[OperandSyntax, ...]:
        return tuple(items)

    def instruction_stmt(self, items: list[Any]) -> Statement:
        requested: int | None = None
        idx = 0
        if isinstance(items[idx], int):
            requested = items[idx]
            idx += 1
        spelling = str(items[idx])
        idx += 1
        operands = items[idx] if idx < len(items) else ()
        return Statement(requested=requested, spelling=spelling, operands=operands)

    def nested_stmt(self, items: list[Any]) -> NestedStatement:
        stmt = items[0]
        assert isinstance(stmt, Statement)
        return NestedStatement(statement=stmt)

    def marked_float(self, items: list[Any]) -> FloatLiteral:
        return FloatLiteral(text=str(items[0]))

    def float_literal(self, items: list[Any]) -> FloatLiteral:
        return FloatLiteral(text="".join(str(item) for item in items))

    def expression(self, items: list[Any]) -> ExpressionSyntax:
        return ExpressionSyntax(tokens=tuple(_flatten(items)))

    def post_inc(self, items: list[Any]) -> tuple[SyntaxToken, ...]:
        return tuple(_flatten(items))

    def pre_dec(self, items: list[Any]) -> tuple[SyntaxToken, ...]:
        return tuple(_flatten(items))

    def addr_seg(self, items: list[Any]) -> tuple[SyntaxToken, ...]:
        return (*_flatten(items), PunctToken(":"))

    def addr_scaled(self, items: list[Any]) -> tuple[SyntaxToken, ...]:
        return (*_flatten(items[0]), PunctToken("*"), *_flatten(items[1]))

    def addr_first(self, items: list[Any]) -> tuple[SyntaxToken, ...]:
        return tuple(_flatten(items))

    def addr_next(self, items: list[Any]) -> tuple[SyntaxToken, ...]:
        return tuple(_flatten(items))

    def addr_body(self, items: list[Any]) -> tuple[SyntaxToken, ...]:
        return tuple(_flatten(items))

    def address(self, items: list[Any]) -> AddressSyntax:
        return AddressSyntax(tokens=(PunctToken("["), *_flatten(items), PunctToken("]")))


_TRANSFORMER = _ToAst()


def with_length(length: int, line: str) -> str:
    """Return `line` prefixed with `LEN <length>, `."""
    return f"LEN {length}, {line}"


def read_line(line: str) -> SourceLine:
    """Parse one line of assembler source into a `SourceLine`, raising `ValueError` on syntax error."""
    stripped = line[:-2] if line.endswith("\r\n") else (line[:-1] if line.endswith("\n") else line)
    if "\n" in stripped or "\r" in stripped:
        raise ValueError(f"{line!r}: source line cannot contain embedded newlines")
    try:
        tree = _PARSER.parse(stripped)
        return _TRANSFORMER.transform(tree)
    except ValueError:
        raise
    except LarkError as error:
        raise ValueError(f"{line!r}: {error}") from None


def read_statement(line: str) -> Statement:
    """Parse a standalone instruction statement line, raising `ValueError` otherwise."""
    parsed = read_line(line)
    if parsed.labels or not isinstance(parsed.body, Statement):
        raise ValueError(f"{line!r} is not an instruction statement")
    return parsed.body
