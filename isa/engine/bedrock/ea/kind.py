"""The EA profile kind: ea/ea.yaml declares a unit's profile, ea/forms/ holds its forms."""

from __future__ import annotations

from bedrock.ea.form.compact import CompactForm
from bedrock.ea.profile import EaProfile
from bedrock.ea.update import UpdateAmount
from bedrock.errors import LoadError
from bedrock.key.name import Name
from bedrock.loader.context import LoadContext
from bedrock.loader.kind import DeclarationKind
from bedrock.unit import Unit
from bedrock.unit.scope import EaProfileName


class EaKind(DeclarationKind[Unit, EaProfile]):
    def check(self, context: LoadContext, unit: Unit, profile: EaProfile) -> None:
        context.space(EaProfileName, None, Name.noun).add(Name(profile.identity), profile.path)
        update = profile.update
        update.use_amounts(
            context.member(UpdateAmount, update.base, unit.path, f"{profile.path}: base update"),
            context.member(UpdateAmount, update.index, unit.path, f"{profile.path}: index update"),
        )
        self._check_shared(context, profile)
        escapes = {length for form in profile.all_forms for length in form.escape_lengths()}
        for form in profile.all_forms:
            length = form.descriptor_length()
            if length is not None and length not in escapes:
                raise LoadError(
                    f"{form.path}: no EXT encoding of {profile.path} is followed by {length} descriptor bytes"
                )
            for pattern in form.bit_patterns():
                if length is None and pattern.width != profile.compact_bits:
                    raise LoadError(f"{form.path}: compact encoding {pattern.text} is not {profile.compact_bits} bits")
                for letter in pattern.letters:
                    field = form.fields.label(letter)
                    assert field is not None
                    field.check_field_width(letter, pattern.run(letter).width, form.path)
            if isinstance(form, CompactForm):
                form.check_payloads()

    @staticmethod
    def _check_shared(context: LoadContext, profile: EaProfile) -> None:
        """The forms a profile shares are forms of one profile, the profile its document compares it with."""
        first: tuple[str, str] | None = None
        for shared in profile.shared:
            form = shared.get()
            owner = next(
                found.path
                for found in context.registry
                if isinstance(found, EaProfile) and any(own is form for own in found.forms)
            )
            if first is None:
                first = (form.path, owner)
            elif owner != first[1]:
                raise LoadError(
                    f"{profile.path}: shared forms come from one profile, but {first[0]} is a form of {first[1]} "
                    f"and {form.path} is a form of {owner}"
                )


EA = EaKind("ea", "ea/ea.yaml", EaProfile)
