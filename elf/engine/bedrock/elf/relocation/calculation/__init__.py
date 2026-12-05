"""Relocation calculations: the vocabulary that a calculation is written in, and the structure of a calculation
(U-147).

A calculation is terms joined by + and -. A term is 0, a value of the vocabulary, or a function of the vocabulary
applied to calculations; each kind of term is in its own module under term/. The vocabulary is the engine's, not the
declarations' (U-147). The notation is a subset of the Python expression grammar, so the standard library `ast` parses
it and this module checks its nodes and names (U-004, D16).
"""

from __future__ import annotations

import ast
from dataclasses import dataclass
from typing import Annotated

from pydantic import PlainValidator

from bedrock.elf.relocation.calculation.term import Term
from bedrock.elf.relocation.calculation.term.call import Call
from bedrock.elf.relocation.calculation.term.value import Value
from bedrock.elf.relocation.calculation.term.zero import Zero


@dataclass(frozen=True)
class Word:
    """A name of the vocabulary. arguments names the parameters of a function; a value has none."""

    name: str
    meaning: str
    arguments: tuple[str, ...] | None = None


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


@dataclass(frozen=True)
class SignedTerm:
    """A term and whether the calculation subtracts it."""

    subtracted: bool
    term: Term


@dataclass(frozen=True)
class Calculation:
    """Terms with their signs, in order. The first term is added."""

    terms: tuple[SignedTerm, ...]

    def plain(self) -> bool:
        """symbol + addend, minus place at most once: what an operand without a relocation annotation takes."""
        signed = [(item.subtracted, item.term) for item in self.terms]
        base = [(False, Value("symbol")), (False, Value("addend"))]
        return signed in (base, [*base, (True, Value("place"))])

    def subtracts_place(self) -> bool:
        """Whether the calculation subtracts place: what a field that an instruction adds to its own address takes."""
        return SignedTerm(True, Value("place")) in self.terms


def parse(text: str) -> Calculation:
    """The calculation that text is written in. Raises ValueError for what the notation does not allow."""
    try:
        tree = ast.parse(text, mode="eval").body
    except SyntaxError:
        raise ValueError(f"calculation {text!r} is not an expression") from None
    return _calculation(tree, text)


def _calculation(node: ast.expr, text: str) -> Calculation:
    terms: list[SignedTerm] = []
    while isinstance(node, ast.BinOp):
        if not isinstance(node.op, (ast.Add, ast.Sub)):
            raise ValueError(f"calculation {text!r}: only + and - join terms")
        terms.append(SignedTerm(isinstance(node.op, ast.Sub), _term(node.right, text)))
        node = node.left
    terms.append(SignedTerm(False, _term(node, text)))
    return Calculation(tuple(reversed(terms)))


def _term(node: ast.expr, text: str) -> Term:
    if isinstance(node, ast.Constant) and type(node.value) is int and node.value == 0:
        return Zero()
    if isinstance(node, ast.Name):
        word = WORDS.get(node.id)
        if word is None or word.arguments is not None:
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


# A calculation as a declaration writes it: a string that the loader parses once.
CalculationText = Annotated[Calculation, PlainValidator(_validate)]
