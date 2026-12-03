"""Relocation calculations: the metasyntax a relocation's calculation is written in, its vocabulary and its parser.

A calculation is terms joined by + and -. A term is a vocabulary name, a call of a vocabulary function, or 0. The
vocabulary is the engine's, not the declarations' (U-147).
"""

from __future__ import annotations

import ast
from dataclasses import dataclass
from typing import Annotated

from pydantic import PlainValidator


@dataclass(frozen=True)
class Word:
    """A name of the vocabulary. arguments names the parameters of a function; a value has none."""

    name: str
    meaning: str
    arguments: tuple[str, ...] | None = None

    @property
    def function(self) -> bool:
        return self.arguments is not None


VOCABULARY: tuple[Word, ...] = (
    Word("symbol", "Run-time byte address of the symbol that the relocation names, after symbol resolution."),
    Word("addend", "Addend of the relocation entry."),
    Word("place", "Run-time byte address of the relocation field."),
    Word("field", "Value that the relocation field holds before the relocation writes it."),
    Word("section_base", "Run-time byte address of the start of the section that defines the symbol."),
    Word("symbol_size", "Byte size of the resolved symbol."),
    Word("load_base", "Run-time load base of the loaded object that holds the relocation."),
    Word("image_base", "Lowest run-time byte address of a loadable segment of the image that holds the relocation."),
    Word("got_base", "Run-time byte address of the global offset table of the loaded object."),
    Word("got", "Run-time byte address of the global offset table slot of the symbol.", ("symbol",)),
    Word("plt", "Run-time byte address of the procedure linkage table entry of the symbol.", ("symbol",)),
    Word("tls", "Byte offset of the thread-local symbol from the thread-local storage base.", ("symbol",)),
    Word(
        "tls_module_offset",
        "Byte offset of the thread-local symbol from the start of the thread-local storage segment of the loaded "
        "object that defines it.",
        ("symbol",),
    ),
    Word("tlsdesc", "Run-time byte address of the TLS descriptor of the thread-local symbol.", ("symbol",)),
    Word("resolver", "Run-time byte address that the resolver function at address x returns.", ("x",)),
    Word("copy", "Copy of the bytes of the resolved symbol.", ("symbol", "symbol_size")),
    Word(
        "tls_descriptor", "Function and argument words of the TLS descriptor of the thread-local symbol.", ("symbol",)
    ),
)
WORDS = {word.name: word for word in VOCABULARY}


class Term:
    """One term of a calculation."""

    def latex(self) -> str:
        raise NotImplementedError


@dataclass(frozen=True)
class Value(Term):
    """A value of the vocabulary."""

    name: str

    def latex(self) -> str:
        return r"\mathit{" + self.name.replace("_", r"\_") + "}"


@dataclass(frozen=True)
class Call(Term):
    """A function of the vocabulary applied to calculations."""

    name: str
    arguments: tuple[Calculation, ...]

    def latex(self) -> str:
        name = self.name.replace("_", r"\_")
        return rf"\operatorname{{{name}}}(" + ", ".join(argument.latex() for argument in self.arguments) + ")"


@dataclass(frozen=True)
class Zero(Term):
    def latex(self) -> str:
        return "0"


@dataclass(frozen=True)
class Calculation:
    """Terms with their signs, in order; the first term has a plus sign."""

    terms: tuple[tuple[int, Term], ...]

    def latex(self) -> str:
        """The calculation as LaTeX math."""
        parts = []
        for index, (sign, term) in enumerate(self.terms):
            if index:
                parts.append("+" if sign > 0 else "-")
            parts.append(term.latex())
        return " ".join(parts)

    def plain(self) -> bool:
        """symbol + addend, minus place at most once: what an operand without a relocation annotation takes."""
        signed = [(sign, term.name if isinstance(term, Value) else None) for sign, term in self.terms]
        base = [(1, "symbol"), (1, "addend")]
        return signed in (base, [*base, (-1, "place")])

    def subtracts_place(self) -> bool:
        return (-1, Value("place")) in self.terms


def parse(text: str) -> Calculation:
    """The calculation text is written in. Raises ValueError for what the metasyntax does not allow."""
    try:
        tree = ast.parse(text, mode="eval").body
    except SyntaxError:
        raise ValueError(f"calculation {text!r} is not an expression") from None
    return _calculation(tree, text)


def _calculation(node: ast.expr, text: str) -> Calculation:
    terms: list[tuple[int, Term]] = []
    while isinstance(node, ast.BinOp):
        if not isinstance(node.op, (ast.Add, ast.Sub)):
            raise ValueError(f"calculation {text!r}: only + and - join terms")
        terms.append((1 if isinstance(node.op, ast.Add) else -1, _term(node.right, text)))
        node = node.left
    terms.append((1, _term(node, text)))
    return Calculation(tuple(reversed(terms)))


def _term(node: ast.expr, text: str) -> Term:
    if isinstance(node, ast.Constant) and node.value == 0 and type(node.value) is int:
        return Zero()
    if isinstance(node, ast.Name):
        word = WORDS.get(node.id)
        if word is None or word.function:
            raise ValueError(f"calculation {text!r}: {node.id} is not a value of the vocabulary")
        return Value(node.id)
    if isinstance(node, ast.Call) and isinstance(node.func, ast.Name) and not node.keywords:
        word = WORDS.get(node.func.id)
        if word is None or word.arguments is None:
            raise ValueError(f"calculation {text!r}: {node.func.id} is not a function of the vocabulary")
        if len(node.args) != len(word.arguments):
            raise ValueError(f"calculation {text!r}: {word.name} takes {len(word.arguments)} arguments")
        return Call(word.name, tuple(_calculation(argument, text) for argument in node.args))
    raise ValueError(f"calculation {text!r}: {ast.unparse(node)} is not a term")


def _validate(value: object) -> Calculation:
    if isinstance(value, Calculation):
        return value
    if not isinstance(value, str):
        raise ValueError("a calculation is a string")
    return parse(value)


CalculationText = Annotated[Calculation, PlainValidator(_validate)]
