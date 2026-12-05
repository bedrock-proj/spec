"""Effective-address `Profile` owning compact/extended encoding spaces and shared forms (D5)."""

from __future__ import annotations

from collections.abc import Mapping

from pydantic import BaseModel, ConfigDict, Field, ValidationInfo, field_validator

from bedrock.declaration.collection import Collection, empty_collection
from bedrock.declaration.entity import Entity
from bedrock.declaration.error import LoadError
from bedrock.declaration.key import KeySpace, Name, Pattern
from bedrock.declaration.reference import Ref
from bedrock.declaration.specification import Spec
from bedrock.ea.form import Form
from bedrock.ea.form.compact import CompactForm
from bedrock.ea.update import UpdateRule
from bedrock.event import Event


class ProfileUpdate(BaseModel):
    """Base and index autoupdate rules declared on an EA `Profile`."""

    model_config = ConfigDict(extra="forbid", arbitrary_types_allowed=True)

    base: UpdateRule
    index: UpdateRule

    @classmethod
    def with_update_rules(cls, rules: Mapping[str, UpdateRule]) -> type[ProfileUpdate]:
        class _BoundProfileUpdate(ProfileUpdate):
            @field_validator("base", "index", mode="before")
            @classmethod
            def _resolve_rule(cls, raw: object, info: ValidationInfo) -> UpdateRule:
                if isinstance(raw, str) and raw in rules:
                    return rules[raw]
                return cls._parse_rule(raw, info)

        return _BoundProfileUpdate

    @field_validator("base", "index", mode="before")
    @classmethod
    def _parse_rule(cls, raw: object, info: ValidationInfo) -> UpdateRule:
        if isinstance(raw, UpdateRule):
            return raw
        if isinstance(raw, str):
            context = info.context
            if isinstance(context, Mapping):
                rules = context.get("update_rules")
                if isinstance(rules, Mapping) and raw in rules:
                    rule = rules[raw]
                    if isinstance(rule, UpdateRule):
                        return rule
            raise ValueError(f"unknown EA update rule {raw!r}")
        raise ValueError(f"invalid EA update rule {raw!r}")


class Profile(Entity):
    """Effective-address profile (`ea/ea.yaml`) governing compact width, forms, and shared forms."""

    model_config = ConfigDict(extra="forbid", arbitrary_types_allowed=True)

    compact_bits: int = Field(gt=0)
    default_event: Ref[Event]
    update: ProfileUpdate
    forms: Collection[Name, Form] = Field(default_factory=lambda: empty_collection("forms", Form))
    shared: tuple[Ref[Form], ...] = ()

    @classmethod
    def with_update_rules(cls, rules: Mapping[str, UpdateRule]) -> type[Profile]:
        """Return a `Profile` validator resolving `update.{base,index}` strings via `rules`."""
        bound_update = ProfileUpdate.with_update_rules(rules)

        class _BoundProfile(Profile):
            update: bound_update  # type: ignore[valid-type]

        return _BoundProfile

    @property
    def is_architectural_name(self) -> bool:
        return True

    @property
    def all_forms(self) -> tuple[Form, ...]:
        """Return own forms followed by shared forms from a parent profile."""
        return (*self.forms.elements, *(ref.target for ref in self.shared))

    def check(self, spec: Spec, address_bits: int) -> None:
        """Verify shared-origin uniformity, non-overlapping encodings, field widths, and payloads."""
        if self.shared:
            owners = {ref.target.owner_path for ref in self.shared}
            if len(owners) != 1:
                raise LoadError(
                    f"{self.path}: shared forms must belong to one profile, found {sorted(map(str, owners))}"
                )

        forms = self.all_forms
        escapes = {length for form in forms for length in form.escape_lengths()}
        compact_space: KeySpace[Pattern] = KeySpace(f"{self.path} compact encodings")
        descriptor_space: KeySpace[Pattern] = KeySpace(f"{self.path} extended descriptors")

        for form in forms:
            desc_len = form.descriptor_length()
            if desc_len is not None and desc_len not in escapes:
                raise LoadError(f"{form.path}: no escape form in {self.path} accepts {desc_len}-byte descriptors")
            for pattern in form.bit_patterns():
                if desc_len is None and pattern.width != self.compact_bits:
                    raise LoadError(f"{form.path}: compact pattern {pattern.bits!r} is not {self.compact_bits} bits")
                for letter in pattern.letters:
                    field = form.fields.get(letter)
                    if field is None:
                        raise LoadError(f"{form.path}: undeclared field letter {letter!r}")
                    field.check_width(letter, pattern.single_run(letter).width, str(form.path))

            if isinstance(form, CompactForm):
                form.check_payloads(address_bits)
                for variant in form.variants:
                    for key_pat in form.key_patterns(variant):
                        compact_space.add(key_pat, form.path)
            else:
                for pattern in form.bit_patterns():
                    descriptor_space.add(pattern, form.path)
