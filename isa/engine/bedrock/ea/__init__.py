"""Effective-address profiles, address calculation, autoupdate rules, and EA forms (D5)."""

from __future__ import annotations

from bedrock.ea.address import (
    Address,
    FieldRegister,
    FixedRegister,
    RegisterField,
    SegmentChoice,
    SegmentField,
    SegmentRegister,
    Update,
)
from bedrock.ea.form import EaField, Form, SizeField
from bedrock.ea.form.compact import (
    CompactEncoding,
    CompactForm,
    CompactVariant,
    EaPayload,
    IntegerCompactForm,
    IntegerPayload,
)
from bedrock.ea.form.compact.escape import EscapeForm, EscapeVariant
from bedrock.ea.form.compact.immediate import ImmediateForm
from bedrock.ea.form.compact.memory import MemoryForm
from bedrock.ea.form.extended import ExtendedForm
from bedrock.ea.profile import Profile, ProfileUpdate
from bedrock.ea.update import UpdateRule
from bedrock.ea.update.one import OneUpdate
from bedrock.ea.update.scale import ScaleUpdate

__all__ = [
    "Address",
    "CompactEncoding",
    "CompactForm",
    "CompactVariant",
    "EaField",
    "EaPayload",
    "EscapeForm",
    "EscapeVariant",
    "ExtendedForm",
    "FieldRegister",
    "FixedRegister",
    "Form",
    "ImmediateForm",
    "IntegerCompactForm",
    "IntegerPayload",
    "MemoryForm",
    "OneUpdate",
    "Profile",
    "ProfileUpdate",
    "RegisterField",
    "ScaleUpdate",
    "SegmentChoice",
    "SegmentField",
    "SegmentRegister",
    "SizeField",
    "Update",
    "UpdateRule",
]
