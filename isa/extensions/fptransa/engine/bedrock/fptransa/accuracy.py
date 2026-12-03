"""FPTRANSA accuracy contracts (manual 16.10): each approximate transcendental instruction names one contract, whose
ID is an index of the FPTRANSA discovery leaf. The result layout is common to every contract (U-106).

The anchors and properties of a contract are declarations that the Sail model checks (U-276). A value is a signed
zero, an infinity, or a rational multiple of 1, pi or sqrt(2), written as `+0`, `-inf`, `1`, `-pi/2` or `sqrt(2)/2`.
An interval is written as `[low, high]`, with a parenthesis at an open end.
"""

from __future__ import annotations

import re
from decimal import Decimal, localcontext
from fractions import Fraction
from typing import Any, Literal, Self

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

from bedrock.collection.emits_keys import EmitsKeysMixin, EmittedKey
from bedrock.cpuid.fixed_field import FixedField
from bedrock.cpuid.kind import CPUID_INDICES
from bedrock.key.number import Number
from bedrock.key.scope import CollectionScope

# The CPUID result for a contract ID (Figure 16-8). Field names are fixed by the compatibility boundary.
RESULT = (
    FixedField("PRESENT", 63, 63, "The instruction and both its S and D encodings are available under this contract."),
    FixedField("D_MAX_ULP_Q8_8", 31, 16, "Certified worst-case D-format ULP bound, rounded upward to unsigned Q8.8."),
    FixedField("S_MAX_ULP_Q8_8", 15, 0, "Certified worst-case S-format ULP bound, rounded upward to unsigned Q8.8."),
)
MAX_CONTRACT_ID = 0xFFFF

_VALUE = re.compile(
    r"(?P<sign>[+-]?)(?:(?P<inf>inf)|(?P<scale>\d*)(?P<constant>pi|sqrt\(2\))(?:/(?P<under>\d+))?"
    r"|(?P<number>\d+)(?:/(?P<divisor>\d+))?)"
)
_INTERVAL = re.compile(r"(?P<open>[\[(])\s*(?P<low>[^,\s]+)\s*,\s*(?P<high>\S+?)\s*(?P<close>[\])])")
# The constants, to more digits than any format resolves.
with localcontext(prec=60):
    _CONSTANTS = {
        "pi": Fraction(Decimal("3.14159265358979323846264338327950288419716939937510582097494459")),
        "sqrt(2)": Fraction(Decimal(2).sqrt()),
    }


def _checked(text: str) -> str:
    if _VALUE.fullmatch(text) is None:
        raise ValueError(f"{text!r} is not a contract value")
    return text


def value_tex(text: str) -> str:
    """A contract value in LaTeX math."""
    return text.replace("sqrt(2)", r"\sqrt{2}").replace("pi", r"\pi").replace("inf", r"\infty")


def value_real(text: str) -> Fraction | None:
    """The real number of a finite contract value, with pi and sqrt(2) as rationals of 60 digits; None for an
    infinity.
    """
    found = _VALUE.fullmatch(text)
    assert found is not None
    if found["inf"]:
        return None
    if found["constant"]:
        magnitude = int(found["scale"] or 1) * _CONSTANTS[found["constant"]] / int(found["under"] or 1)
    else:
        magnitude = Fraction(int(found["number"]), int(found["divisor"] or 1))
    return -magnitude if found["sign"] == "-" else magnitude


class Interval(BaseModel):
    """An interval of real values, from its written form."""

    text: str
    low: str
    high: str

    @classmethod
    def parse(cls, text: str) -> Interval:
        found = _INTERVAL.fullmatch(text)
        if found is None:
            raise ValueError(f"{text!r} is not an interval")
        return cls(text=text, low=_checked(found["low"]), high=_checked(found["high"]))

    def tex(self) -> str:
        return value_tex(self.text)


class Anchor(BaseModel):
    """A point value of the reference function: its result at a source, one result for each function of a contract
    with more than one.
    """

    model_config = ConfigDict(extra="forbid")

    source: str
    result: str | list[str]

    @field_validator("source")
    @classmethod
    def _source(cls, value: str) -> str:
        return _checked(value)

    @field_validator("result")
    @classmethod
    def _result(cls, value: str | list[str]) -> str | list[str]:
        for item in [value] if isinstance(value, str) else value:
            _checked(item)
        return value

    def results(self) -> list[str]:
        return [self.result] if isinstance(self.result, str) else self.result


class Symmetry(BaseModel):
    """The reference function is odd or even."""

    model_config = ConfigDict(extra="forbid")

    symmetry: Literal["odd", "even"]

    def text(self) -> str:
        return self.symmetry


class Monotonic(BaseModel):
    """The result does not decrease (or not increase) as the source increases, over an interval of sources, or over
    the contract domain when the interval is omitted.
    """

    model_config = ConfigDict(extra="forbid")

    monotonic: Literal["nondecreasing", "nonincreasing"]
    over: str | None = None

    @field_validator("over")
    @classmethod
    def _over(cls, value: str | None) -> str | None:
        if value is not None:
            Interval.parse(value)
        return value

    def interval(self) -> Interval | None:
        return Interval.parse(self.over) if self.over is not None else None

    def text(self) -> str:
        found = self.interval()
        return f"{self.monotonic} on " + (f"${found.tex()}$" if found is not None else "the contract domain")


class Range(BaseModel):
    """The interval that every result is in."""

    model_config = ConfigDict(extra="forbid")

    range: str

    @field_validator("range")
    @classmethod
    def _range(cls, value: str) -> str:
        Interval.parse(value)
        return value

    def interval(self) -> Interval:
        return Interval.parse(self.range)

    def text(self) -> str:
        found = self.interval()
        if found.high == "+inf":
            return f"result is at least ${value_tex(found.low)}$"
        if found.low == "-inf":
            return f"result is at most ${value_tex(found.high)}$"
        return f"result is in ${found.tex()}$"


Property = Symmetry | Monotonic | Range


class AccuracyContract(BaseModel, EmitsKeysMixin):
    """The guarantee an approximate transcendental instruction gives. Its error metric and ISA maximum are common
    to every contract and are stated in the FPTRANSA chapter. notation gives the reference function at a source {x} in
    LaTeX math, one for each result. notes holds the guarantees that no property declaration gives.
    """

    model_config = ConfigDict(extra="forbid")

    contract_id: int = Field(ge=1, le=MAX_CONTRACT_ID)
    reference: str
    notation: str | list[str]
    domain: str
    special_values: list[str]
    anchors: list[Anchor]
    properties: list[Property]
    notes: list[str] = []

    @model_validator(mode="after")
    def _anchor_results(self) -> Self:
        if any(len(anchor.results()) != len(self.notations()) for anchor in self.anchors):
            raise ValueError(f"contract {self.contract_id}: an anchor needs one result for each notation")
        return self

    def notations(self) -> list[str]:
        return [self.notation] if isinstance(self.notation, str) else self.notation

    def anchor_texts(self) -> list[str]:
        """Each anchor in LaTeX: the reference function at the source, and its result."""
        texts = []
        for anchor in self.anchors:
            source = value_tex(anchor.source)
            texts.append(
                " and ".join(
                    f"${notation.replace('{x}', source)} = {value_tex(result)}$"
                    for notation, result in zip(self.notations(), anchor.results(), strict=True)
                )
            )
        return texts

    def property_texts(self) -> list[str]:
        return [found.text() for found in self.properties] + self.notes

    def emitted_keys(self, context: Any, parent: Any, where: str) -> list[EmittedKey]:
        """The contract ID is an index of the owning extension's discovery leaf."""
        indices = f"{context.registry.origin(parent.path)}/{CPUID_INDICES.name}"
        key: Number[Any, CollectionScope] = Number(self.contract_id, self.contract_id)
        return [EmittedKey(CollectionScope, indices, key, f"{parent.path} accuracy contract")]
