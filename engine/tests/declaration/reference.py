"""Unit tests for `Ref[T]` and `LocalName[T]`."""

from __future__ import annotations

import pytest
from pydantic import BaseModel

from bedrock.declaration.error import LoadError
from bedrock.declaration.reference import LocalName, Ref


class _Target:
    pass


class _Other:
    pass


class _Holder(BaseModel):
    ref: Ref[_Target]
    local: LocalName[_Target]


def test_ref_and_local_name_resolution_and_type_checking() -> None:
    holder = _Holder.model_validate({"ref": "isa/ITEM", "local": "BIT"})
    assert not holder.ref.resolved
    assert not holder.local.bound

    with pytest.raises(LoadError):
        _ = holder.ref.target
    with pytest.raises(LoadError):
        _ = holder.local.target

    with pytest.raises(LoadError, match="expected _Target"):
        holder.ref.resolve(_Other())
    with pytest.raises(LoadError, match="expected _Target"):
        holder.local.bind(_Other())

    target = _Target()
    holder.ref.resolve(target)
    holder.local.bind(target)
    assert holder.ref.resolved and holder.ref.target is target
    assert holder.local.bound and holder.local.target is target


def test_a_resolved_reference_stays_resolved_in_another_declaration() -> None:
    # D2: after resolution no consumer sees an unresolved reference, also when a model takes the reference over.
    target = _Target()
    holder = _Holder.model_validate({"ref": "isa/ITEM", "local": "BIT"})
    holder.ref.resolve(target)
    holder.local.bind(target)
    taken = _Holder(ref=holder.ref, local=holder.local)
    assert taken.ref.target is target
    assert taken.local.target is target
