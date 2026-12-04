"""MAX_VLEN, the largest vector length of an implementation: max_vlen.yaml names the CPUID field that reports it."""

from __future__ import annotations

from bedrock.cpuid.field import CpuidField
from bedrock.cpuid.index import CpuidIndex
from bedrock.entity import Entity
from bedrock.errors import LoadError
from bedrock.loader.kind import DeclarationKind
from bedrock.loader.registry import Registry
from bedrock.path import parent_path
from bedrock.ref import Ref
from bedrock.unit import Unit


class MaxVlen(Entity):
    """field reports MAX_VLEN as the base-2 logarithm of its quadwords; its range gives the values of MAX_VLEN."""

    field: Ref[CpuidField]

    def values(self, registry: Registry) -> tuple[int, ...]:
        """Every MAX_VLEN in bits, in the order of the field values. The index in registry that holds the field
        gives the field's values.
        """
        reported = self.field.get()
        holder = parent_path(reported.path)
        index = registry.get(holder) if holder is not None else None
        assert isinstance(index, CpuidIndex), "a CPUID index holds every CPUID field"
        values = index.values(reported)
        if values is None:
            raise LoadError(f"{self.path}: {reported.path} is not a CPUID field with a range of values")
        return tuple(64 << quadwords for quadwords in values.values())


MAX_VLEN = DeclarationKind[Unit, MaxVlen]("max_vlen", "max_vlen.yaml", MaxVlen)
