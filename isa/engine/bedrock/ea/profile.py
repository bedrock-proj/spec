"""Effective-address `Profile` owning compact/extended encoding spaces and shared forms (D5)."""

from __future__ import annotations

import itertools
from collections.abc import Mapping
from dataclasses import dataclass

from pydantic import BaseModel, ConfigDict, Field, ValidationInfo, field_validator

from bedrock.declaration.collection import Collection, empty_collection
from bedrock.declaration.entity import Entity
from bedrock.declaration.error import LoadError
from bedrock.declaration.key import BitRange, KeySpace, Name, Pattern
from bedrock.declaration.reference import Ref
from bedrock.declaration.specification import Spec
from bedrock.ea.address import Update
from bedrock.ea.form import Form
from bedrock.ea.form.compact import CompactForm
from bedrock.ea.form.compact.escape import EscapeForm
from bedrock.ea.form.extended import ExtendedForm
from bedrock.ea.update import UpdateRule
from bedrock.event import Event


@dataclass(frozen=True)
class CompactIndexRow:
    """One compact encoding row for `Profile`'s Compact Encodings index table."""

    bits: str
    values: tuple[int, ...]
    contiguous: bool
    has_uniform_step: bool
    notation: str | None
    form: Form
    descriptor_bytes: int | None
    payload_label: str | None


@dataclass(frozen=True)
class DescriptorIndexRow:
    """One extended descriptor row for `Profile`'s Extended Descriptors index table."""

    byte_groups: tuple[str, ...]
    notation: str
    form: ExtendedForm


def _format_value_range(values: list[int]) -> tuple[bool, bool]:
    steps = {second - first for first, second in itertools.pairwise(values)}
    contiguous = steps <= {1}
    has_uniform_step = not contiguous and len(steps) == 1 and len(values) > 2
    return contiguous, has_uniform_step


def _pattern_bounds(pattern: Pattern) -> tuple[int, int]:
    mask, value = pattern.fixed_mask_and_value()
    free = ((1 << pattern.width) - 1) & ~mask
    return value, value | free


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

    def compact_rows(self, address_bits: int) -> tuple[CompactIndexRow, ...]:
        """Return compact encoding table rows sorted by minimum compact encoding integer value."""
        compact_range = BitRange(msb=self.compact_bits - 1, lsb=0)
        found: list[tuple[list[int], CompactIndexRow]] = []
        for form in self.all_forms:
            if not isinstance(form, CompactForm):
                continue
            for enc in form.encodings(address_bits):
                values = sorted(enc.pattern.values_in(compact_range))
                contiguous, has_uniform_step = _format_value_range(values)
                payload_label = form.payload_name(enc.payload) if enc.payload is not None else None
                notation = form.notation(enc.variant, payload_label)
                desc_bytes = form.descriptor_bytes(enc.variant) or None
                found.append(
                    (
                        values,
                        CompactIndexRow(
                            bits=enc.pattern.bits,
                            values=tuple(values),
                            contiguous=contiguous,
                            has_uniform_step=has_uniform_step,
                            notation=notation,
                            form=form,
                            descriptor_bytes=desc_bytes,
                            payload_label=payload_label,
                        ),
                    )
                )
        found.sort(key=lambda pair: pair[0])
        return tuple(row for _, row in found)

    def descriptor_rows(self, address_bits: int) -> tuple[DescriptorIndexRow, ...]:
        """Return extended descriptor table rows sorted by descriptor byte count and bit range."""
        extended = [form for form in self.all_forms if isinstance(form, ExtendedForm)]
        extended.sort(key=lambda form: (form.descriptor_length(), _pattern_bounds(form.encoding)))
        return tuple(
            DescriptorIndexRow(
                byte_groups=form.descriptor_byte_strings(),
                notation=form.notations(address_bits)[0],
                form=form,
            )
            for form in extended
        )

    def escape_forms(self) -> tuple[EscapeForm, ...]:
        """Return own EXT escape forms anchored at the Extended Descriptors table."""
        return tuple(form for form in self.forms if isinstance(form, EscapeForm))

    def own_documented_forms(self) -> tuple[Form, ...]:
        """Return own forms with dedicated sections (excluding EXT escape forms)."""
        return tuple(form for form in self.forms if not isinstance(form, EscapeForm))

    def shared_update_forms(self) -> tuple[Form, ...]:
        """Return shared autoupdate forms that use this profile's own update rules."""
        return tuple(
            ref.target for ref in self.shared if (addr := ref.target.memory_address()) is not None and addr.has_update()
        )

    def unused_shared_forms(self, source: Profile) -> tuple[Form, ...]:
        """Return forms of `source` omitted from this profile's `all_forms`."""
        used = {form.path for form in self.all_forms}
        return tuple(form for form in source.forms if form.path not in used)

    def form_update_qualifier(self, form: Form) -> str:
        """Return `'post'`, `'pre'`, `'plain'`, or `''` distinguishing shared-title autoupdate forms."""
        addr = form.memory_address()
        if addr is not None and addr.has_update():
            _, update_kind, _ = addr.updated_parts()[0]
            return "post" if update_kind is Update.POST_INC else "pre"
        siblings = [other for other in self.all_forms if other.title == form.title and other is not form]
        return "plain" if siblings else ""

    @staticmethod
    def is_extended_form(form: Form) -> bool:
        """Return True when `form` is an `ExtendedForm`."""
        return isinstance(form, ExtendedForm)
