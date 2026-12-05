"""The Sail function that says whether a CPUID predicate holds, and the implementation's function it reads. Both
name the index that holds the predicate after its leaf, since predicates of different indices may share a name.
"""

from __future__ import annotations

from bedrock.cpuid.field import PredicateField
from bedrock.sail.cpuid.leaf import name
from bedrock.sail.declaration.entity import lowercase
from bedrock.specification import Isa


def _name(isa: Isa, field: PredicateField) -> str:
    assert field.path.parent is not None
    return f"{name(isa, field.path.parent)}_{lowercase(field.identity)}"


def function(isa: Isa, field: PredicateField) -> str:
    """The function that says whether `field` holds."""
    return f"cpuid_has_{_name(isa, field)}"


def configured(isa: Isa, field: PredicateField) -> str:
    """The implementation's function that says whether `field` holds, when the declaration does not fix it."""
    return f"config_has_{_name(isa, field)}"
