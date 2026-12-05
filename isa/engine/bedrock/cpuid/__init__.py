"""CPUID classes, leaves, indices, fields, engine-fixed headers, and extension discovery (D5)."""

from __future__ import annotations

from bedrock.cpuid.classes import CpuidClass
from bedrock.cpuid.discovery import discovery_leaves
from bedrock.cpuid.field import CpuidField, NumberField, NumberRange, PredicateField
from bedrock.cpuid.header import MAX_CLASS, MAX_INDEX, MAX_LEAF, SELECTOR, CpuidHeader, HeaderField, selector
from bedrock.cpuid.index import CpuidIndex
from bedrock.cpuid.leaf import CpuidLeaf

__all__ = [
    "MAX_CLASS",
    "MAX_INDEX",
    "MAX_LEAF",
    "SELECTOR",
    "CpuidClass",
    "CpuidField",
    "CpuidHeader",
    "CpuidIndex",
    "CpuidLeaf",
    "HeaderField",
    "selector",
    "NumberField",
    "NumberRange",
    "PredicateField",
    "discovery_leaves",
]
