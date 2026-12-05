"""Engine-defined CPUID selector and leaf index-0 header layouts (U-104, D5, D15)."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class HeaderField:
    """Architectural bit slice fixed by the CPUID header specification."""

    name: str
    msb: int
    lsb: int
    description: str


SELECTOR: tuple[HeaderField, ...] = (
    HeaderField("class", 63, 32, "CPUID information class."),
    HeaderField("leaf", 31, 16, "Information leaf within the selected class."),
    HeaderField("index", 15, 0, "Result index within the selected leaf."),
)


def selector(class_value: int, leaf: int, index: int = 0) -> int:
    """The CPUID selector of index `index` in leaf `leaf` of class `class_value`, laid out as `SELECTOR`."""
    return sum(value << field.lsb for field, value in zip(SELECTOR, (class_value, leaf, index), strict=True))


MAX_CLASS = HeaderField("MAX_CLASS", 63, 32, "Greatest class the implementation recognizes.")
MAX_LEAF = HeaderField("MAX_LEAF", 31, 16, "Greatest leaf recognized within the selected class.")
MAX_INDEX = HeaderField("MAX_INDEX", 15, 0, "Greatest index recognized within the selected leaf.")


class CpuidHeader:
    """Header layout rules for CPUID leaf index 0 across classes and leaf numbers (U-104)."""

    ROOT: tuple[HeaderField, ...] = (MAX_CLASS, MAX_LEAF, MAX_INDEX)
    DIRECTORY: tuple[HeaderField, ...] = (MAX_LEAF, MAX_INDEX)
    INFORMATION: tuple[HeaderField, ...] = (MAX_INDEX,)

    @classmethod
    def for_leaf(cls, class_value: int, leaf_number: int) -> tuple[HeaderField, ...]:
        """Return the engine-fixed index-0 header fields for `(class_value, leaf_number)`."""
        if leaf_number == 0:
            return cls.ROOT if class_value == 0 else cls.DIRECTORY
        return cls.INFORMATION
