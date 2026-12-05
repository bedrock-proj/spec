"""FPTRANSA accuracy contracts and shared CPUID discovery result fields (D4, D5, U-106, U-276)."""

from __future__ import annotations

import re
from typing import ClassVar, Literal, Self

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

from bedrock.cpuid.header import HeaderField
from bedrock.declaration.error import LoadError
from bedrock.declaration.specification import Spec
from bedrock.declaration.tex_text import TexText
from bedrock.instruction import Instruction

# CPUID discovery leaf result layout shared by all FPTRANSA accuracy contracts (Figure 16-8).
RESULT: tuple[HeaderField, ...] = (
    HeaderField(
        "PRESENT",
        63,
        63,
        "The instruction and both its S and D encodings are available under this contract.",
    ),
    HeaderField(
        "D_MAX_ULP_Q8_8",
        31,
        16,
        "Certified worst-case D-format ULP bound, rounded upward to unsigned Q8.8.",
    ),
    HeaderField(
        "S_MAX_ULP_Q8_8",
        15,
        0,
        "Certified worst-case S-format ULP bound, rounded upward to unsigned Q8.8.",
    ),
)
MAX_CONTRACT_ID = 0xFFFF

_VALUE = re.compile(
    r"(?P<sign>[+-]?)(?:(?P<inf>inf)|(?P<scale>\d*)(?P<constant>pi|sqrt\(2\))(?:/(?P<under>\d+))?"
    r"|(?P<number>\d+)(?:/(?P<divisor>\d+))?)"
)
_INTERVAL = re.compile(r"(?P<open>[\[(])\s*(?P<low>[^,\s]+)\s*,\s*(?P<high>\S+?)\s*(?P<close>[\])])")


def _checked_contract_value(text: str) -> str:
    if _VALUE.fullmatch(text) is None:
        raise ValueError(f"{text!r} is not a contract value")
    return text


class Interval(BaseModel):
    """Real interval parsed from `[low, high]` or `(low, high]` notation."""

    model_config = ConfigDict(frozen=True, extra="forbid")

    text: str
    low: str
    high: str
    open_left: bool
    open_right: bool

    @classmethod
    def parse(cls, text: str) -> Interval:
        """Parse bracketed real interval bounds validated as contract values."""
        found = _INTERVAL.fullmatch(text)
        if found is None:
            raise ValueError(f"{text!r} is not an interval")
        return cls(
            text=text,
            low=_checked_contract_value(found["low"]),
            high=_checked_contract_value(found["high"]),
            open_left=found["open"] == "(",
            open_right=found["close"] == ")",
        )


class Anchor(BaseModel):
    """Exact point identity of the reference function declared on a contract."""

    model_config = ConfigDict(frozen=True, extra="forbid")

    source: str
    result: str | tuple[str, ...]

    @field_validator("source")
    @classmethod
    def _validate_source(cls, value: str) -> str:
        return _checked_contract_value(value)

    @field_validator("result")
    @classmethod
    def _validate_result(cls, value: str | tuple[str, ...]) -> str | tuple[str, ...]:
        items = (value,) if isinstance(value, str) else value
        if not items:
            raise ValueError("anchor result must not be empty")
        for item in items:
            _checked_contract_value(item)
        return value

    def results(self) -> tuple[str, ...]:
        """Return one expected result expression per output notation."""
        return (self.result,) if isinstance(self.result, str) else self.result


class Symmetry(BaseModel):
    """Odd or even function symmetry property."""

    model_config = ConfigDict(frozen=True, extra="forbid")

    symmetry: Literal["odd", "even"]


class Monotonic(BaseModel):
    """Monotonicity property over the full domain or a specified interval."""

    model_config = ConfigDict(frozen=True, extra="forbid")

    monotonic: Literal["nondecreasing", "nonincreasing"]
    over: str | None = None

    @field_validator("over")
    @classmethod
    def _validate_over(cls, value: str | None) -> str | None:
        if value is not None:
            Interval.parse(value)
        return value

    def interval(self) -> Interval | None:
        """Parsed sub-interval when `over` is present."""
        return Interval.parse(self.over) if self.over is not None else None


class Range(BaseModel):
    """Output range bound guarantee for every domain input."""

    model_config = ConfigDict(frozen=True, extra="forbid")

    range: str

    @field_validator("range")
    @classmethod
    def _validate_range(cls, value: str) -> str:
        Interval.parse(value)
        return value

    def interval(self) -> Interval:
        """Parsed interval bounds."""
        return Interval.parse(self.range)


type Property = Symmetry | Monotonic | Range


class AccuracyContract(BaseModel):
    """Declarative accuracy guarantee for an approximate transcendental instruction."""

    model_config = ConfigDict(frozen=True, extra="forbid", arbitrary_types_allowed=True)

    result_fields: ClassVar[tuple[HeaderField, ...]] = RESULT

    contract_id: int = Field(ge=1, le=MAX_CONTRACT_ID)
    reference: TexText = Field(min_length=1)
    notation: str | tuple[str, ...]
    domain: TexText = Field(min_length=1)
    special_values: tuple[TexText, ...] = ()
    anchors: tuple[Anchor, ...] = ()
    properties: tuple[Property, ...] = ()
    notes: tuple[TexText, ...] = ()

    @model_validator(mode="after")
    def _check_anchor_counts(self) -> Self:
        expected = len(self.notations())
        if expected == 0:
            raise ValueError(f"contract {self.contract_id}: notation must not be empty")
        if any(len(anchor.results()) != expected for anchor in self.anchors):
            raise ValueError(f"contract {self.contract_id}: each anchor needs {expected} result(s)")
        return self

    def notations(self) -> tuple[str, ...]:
        """Return one math pattern template per output value."""
        return (self.notation,) if isinstance(self.notation, str) else self.notation


class AccuracyContractMixin(BaseModel):
    """Schema extension attaching an optional `AccuracyContract` to FPTRANSA `Instruction`s."""

    accuracy_contract: AccuracyContract | None = None


def check_accuracy_contracts(spec: Spec) -> None:
    """Verify unique `contract_id` across instructions declaring `accuracy_contract`."""
    seen: dict[int, str] = {}
    for entity in spec.entities.values():
        if isinstance(entity, Instruction) and isinstance(entity, AccuracyContractMixin):
            contract = entity.accuracy_contract
            if contract is None:
                continue
            prev = seen.get(contract.contract_id)
            if prev is not None:
                raise LoadError(
                    f"{entity.path}: duplicate accuracy contract_id {contract.contract_id} (already used by {prev})",
                    file=entity.source_file,
                )
            seen[contract.contract_id] = str(entity.path)
