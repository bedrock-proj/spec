"""Value sets, modular operand-width bounds, and expression evaluation (U-280)."""

from __future__ import annotations

from abc import ABC, abstractmethod
from collections.abc import Iterable, Mapping, Sequence
from dataclasses import dataclass
from typing import Self

from bedrock.assembler.statement import IntToken, NameToken, PunctToken, SymbolToken, SyntaxToken


class Values(ABC):
    """Set of concrete or symbolic values accepted by one operand syntax hole."""

    @abstractmethod
    def __and__(self, other: Values) -> Self: ...

    @abstractmethod
    def __sub__(self, other: Values) -> Self: ...

    @abstractmethod
    def __bool__(self) -> bool: ...

    @abstractmethod
    def sample(self) -> str:
        """Return assembler source text for one non-empty member of this set."""

    @abstractmethod
    def single(self) -> Self:
        """Return a singleton set containing the member emitted by `sample()`."""

    def __le__(self, other: Values) -> bool:
        return not (self - other)


def _natural_key(name: str) -> tuple[str, int]:
    stem = name.rstrip("0123456789")
    return stem, int(name[len(stem) :] or -1)


@dataclass(frozen=True)
class Names(Values):
    """Architectural register (or pair) spellings accepted at a hole."""

    names: frozenset[str]

    def __and__(self, other: Values) -> Names:
        if not isinstance(other, Names):
            raise TypeError(f"cannot intersect Names with {type(other).__name__}")
        return Names(self.names & other.names)

    def __sub__(self, other: Values) -> Names:
        if not isinstance(other, Names):
            raise TypeError(f"cannot subtract {type(other).__name__} from Names")
        return Names(self.names - other.names)

    def __bool__(self) -> bool:
        return bool(self.names)

    def sample(self) -> str:
        return min(self.names, key=_natural_key)

    def single(self) -> Names:
        return Names(frozenset({self.sample()}))


@dataclass(frozen=True, order=True)
class Unknown:
    """Symbolic payload width allowed when the assembler defers resolution to a relocation."""

    bits: int
    relative: bool = False


type Endpoint = int | None
type Interval = tuple[Endpoint, Endpoint]


def _ge_bound(low: int | None, high: int | None) -> bool:
    """True when `[low, high]` is non-empty (`low <= high` with `None` as +/-infinity)."""
    if low is None or high is None:
        return True
    return low <= high


def _low_key(low: int | None) -> tuple[int, int]:
    return (0, 0) if low is None else (1, low)


def _min_low(a: int | None, b: int | None) -> int | None:
    if a is None or b is None:
        return None
    return min(a, b)


def _max_low(a: int | None, b: int | None) -> int | None:
    if a is None:
        return b
    if b is None:
        return a
    return max(a, b)


def _min_high(a: int | None, b: int | None) -> int | None:
    if a is None:
        return b
    if b is None:
        return a
    return min(a, b)


def _max_high(a: int | None, b: int | None) -> int | None:
    if a is None or b is None:
        return None
    return max(a, b)


def _adjacent_or_overlapping(prev_high: int | None, next_low: int | None) -> bool:
    if prev_high is None or next_low is None:
        return True
    return next_low <= prev_high + 1


def _nearest_zero(low: int | None, high: int | None) -> int:
    if (low is None or low <= 0) and (high is None or 0 <= high):
        return 0
    if low is not None and low > 0:
        return low
    assert high is not None
    return high


@dataclass(frozen=True)
class Integers(Values):
    """Integer intervals (potentially unbounded via `None`) and deferred relocation widths."""

    intervals: tuple[Interval, ...]
    unknown: frozenset[Unknown] = frozenset()

    @classmethod
    def of(cls, intervals: Iterable[Interval], unknown: Iterable[Unknown] = ()) -> Integers:
        """Normalize overlapping or adjacent intervals into canonical sorted union form."""
        valid = sorted((iv for iv in intervals if _ge_bound(iv[0], iv[1])), key=lambda iv: _low_key(iv[0]))
        merged: list[Interval] = []
        for low, high in valid:
            if merged and _adjacent_or_overlapping(merged[-1][1], low):
                merged[-1] = (_min_low(merged[-1][0], low), _max_high(merged[-1][1], high))
            else:
                merged.append((low, high))
        return cls(tuple(merged), frozenset(unknown))

    @classmethod
    def point(cls, value: int) -> Integers:
        return cls(((value, value),))

    @classmethod
    def known(cls) -> Integers:
        """All known integer values without symbolic relocations."""
        return _KNOWN

    def __and__(self, other: Values) -> Integers:
        if not isinstance(other, Integers):
            raise TypeError(f"cannot intersect Integers with {type(other).__name__}")
        found: list[Interval] = []
        for low, high in self.intervals:
            for o_low, o_high in other.intervals:
                iv_low = _max_low(low, o_low)
                iv_high = _min_high(high, o_high)
                if _ge_bound(iv_low, iv_high):
                    found.append((iv_low, iv_high))
        return Integers.of(found, self.unknown & other.unknown)

    def __sub__(self, other: Values) -> Integers:
        if not isinstance(other, Integers):
            raise TypeError(f"cannot subtract {type(other).__name__} from Integers")
        remaining = list(self.intervals)
        for cut_low, cut_high in other.intervals:
            next_list: list[Interval] = []
            for low, high in remaining:
                if (cut_high is not None and low is not None and cut_high < low) or (
                    cut_low is not None and high is not None and cut_low > high
                ):
                    next_list.append((low, high))
                    continue
                if cut_low is not None and _ge_bound(low, cut_low - 1):
                    next_list.append((low, _min_high(high, cut_low - 1)))
                if cut_high is not None and _ge_bound(cut_high + 1, high):
                    next_list.append((_max_low(low, cut_high + 1), high))
            remaining = next_list
        return Integers.of(remaining, self.unknown - other.unknown)

    def __bool__(self) -> bool:
        return bool(self.intervals or self.unknown)

    def __contains__(self, value: object) -> bool:
        if not isinstance(value, int) or isinstance(value, bool):
            return False
        for low, high in self.intervals:
            above_low = low is None or low <= value
            below_high = high is None or value <= high
            if above_low and below_high:
                return True
        return False

    def symbols(self, widths: frozenset[int]) -> Integers:
        """Keep only `Unknown` entries whose payload bit widths belong to `widths`."""
        return Integers(self.intervals, frozenset(item for item in self.unknown if item.bits in widths))

    def sample(self) -> str:
        if not self.intervals:
            found = min(self.unknown)
            return f"label@{'rel' if found.relative else 'abs'}{found.bits}"
        return str(self._nearest())

    def single(self) -> Integers:
        if not self.intervals:
            return Integers((), frozenset({min(self.unknown)}))
        return Integers.point(self._nearest())

    def _nearest(self) -> int:
        return min((_nearest_zero(low, high) for low, high in self.intervals), key=abs)


_KNOWN = Integers(((None, None),))


class TokenValues(Values):
    """Extension-defined single-token value set (e.g., floating-point literals)."""

    @abstractmethod
    def read(self, token: str) -> int | None:
        """Encode `token` into the hole's bit representation, or return `None`."""


@dataclass(frozen=True)
class Statements(Values):
    """Parenthesized nested instruction statement placeholder (e.g., `REPcc` body)."""

    present: bool = True
    sample_text: str = "()"

    def __and__(self, other: Values) -> Statements:
        if not isinstance(other, Statements):
            raise TypeError(f"cannot intersect Statements with {type(other).__name__}")
        return Statements(self.present and other.present, self.sample_text)

    def __sub__(self, other: Values) -> Statements:
        if not isinstance(other, Statements):
            raise TypeError(f"cannot subtract {type(other).__name__} from Statements")
        return Statements(self.present and not other.present, self.sample_text)

    def __bool__(self) -> bool:
        return self.present

    def sample(self) -> str:
        return self.sample_text

    def single(self) -> Statements:
        return self


@dataclass(frozen=True)
class SymbolExpr:
    """Expression containing one or more unresolved symbol terms."""

    text: str
    terms: tuple[SymbolToken, ...]


def field_integers(
    bits: int,
    signed: bool,
    width: int | None,
    values: frozenset[int] | None,
    unknown: bool,
) -> Integers:
    """Compute accepted source integers for a `bits`-wide field or payload at `width` (U-280)."""
    patterns = _intervals(values) if values is not None else [(0, (1 << bits) - 1)]
    half = 1 << (bits - 1)
    extended: list[Interval] = []
    for low, high in patterns:
        if not signed or high < half:
            extended.append((low, high))
        elif low >= half:
            extended.append((low - (1 << bits), high - (1 << bits)))
        else:
            extended += [(low, half - 1), (-half, high - (1 << bits))]
    found: list[Interval] = (
        extended
        if width is None
        else [
            piece
            for low, high in extended
            if low is not None and high is not None
            for piece in _at_width(low, high, width)
        ]
    )
    return Integers.of(found, (Unknown(bits),) if unknown else ())


def _at_width(low: int, high: int, width: int) -> list[Interval]:
    modulus = 1 << width
    if high - low + 1 >= modulus:
        residues = [(0, modulus - 1)]
    elif low % modulus <= high % modulus:
        residues = [(low % modulus, high % modulus)]
    else:
        residues = [(low % modulus, modulus - 1), (0, high % modulus)]
    found: list[Interval] = list(residues)
    for start, end in residues:
        if end >= modulus // 2:
            found.append((max(start, modulus // 2) - modulus, end - modulus))
    return found


def _intervals(values: frozenset[int]) -> list[tuple[int, int]]:
    found: list[tuple[int, int]] = []
    for value in sorted(values):
        if found and value == found[-1][1] + 1:
            found[-1] = (found[-1][0], value)
        else:
            found.append((value, value))
    return found


def _render_tokens(tokens: Sequence[SyntaxToken]) -> str:
    out: list[str] = []
    for tok in tokens:
        if isinstance(tok, IntToken):
            out.append(tok.raw)
        elif isinstance(tok, NameToken):
            out.append(tok.name)
        elif isinstance(tok, SymbolToken):
            out.append(tok.raw)
        else:
            out.append(tok.text)
    return " ".join(out)


def eval_expression(
    tokens: Sequence[SyntaxToken],
    registers: frozenset[str],
    *,
    expected: Integers,
    distance: Integers | None,
    address: int,
    widths: Mapping[str, int] | None,
    literal_only: bool = False,
) -> int | SymbolExpr | None:
    """Evaluate `tokens` as an integer or unresolved `SymbolExpr` if accepted by `expected`."""
    if not tokens:
        return None
    if literal_only:
        if len(tokens) == 1 and isinstance(tokens[0], IntToken) and tokens[0].value in expected:
            return tokens[0].value
        return None

    idx = 0
    sign = 1
    if isinstance(tokens[0], PunctToken) and tokens[0].text in ("+", "-"):
        sign = -1 if tokens[0].text == "-" else 1
        idx = 1

    total = 0
    terms: list[SymbolToken] = []
    while idx < len(tokens):
        tok = tokens[idx]
        idx += 1
        if isinstance(tok, IntToken):
            total += sign * tok.value
        elif isinstance(tok, NameToken):
            if tok.name.upper() in registers:
                return None
            terms.append(SymbolToken(name=tok.name, relocation=None, quoted=False, raw=tok.name))
        elif isinstance(tok, SymbolToken):
            terms.append(tok)
        else:
            return None

        if idx < len(tokens):
            op = tokens[idx]
            idx += 1
            if not isinstance(op, PunctToken) or op.text not in ("+", "-") or idx >= len(tokens):
                return None
            sign = -1 if op.text == "-" else 1

    relative = distance is not None
    if terms:
        if widths is None:
            taken = any(item.relative == relative for item in expected.unknown)
        else:
            taken = all(
                term.raw in widths and Unknown(widths[term.raw], relative) in expected.unknown for term in terms
            )
        return SymbolExpr(text=_render_tokens(tokens), terms=tuple(terms)) if taken else None

    if distance is not None:
        return total if total in expected and (total - address) in distance else None
    return total if total in expected else None
