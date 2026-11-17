"""The EA profile kind: ea/ea.yaml declares a unit's profile, ea/forms/ holds its forms."""

from __future__ import annotations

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
        amounts = context.visible_members(UpdateAmount, unit.path)
        for register, amount in (("base", profile.update.base), ("index", profile.update.index)):
            if amount not in amounts:
                raise LoadError(f"{profile.path}: {register} update {amount!r} is not one of {sorted(amounts)}")
        escapes = {length for form in profile.forms for length in form.escape_lengths()}
        for form in profile.forms:
            length = form.descriptor_length()
            if length is not None and length not in escapes:
                raise LoadError(
                    f"{form.path}: no EXT encoding of {profile.path} is followed by {length} descriptor bytes"
                )
            for pattern in form.bit_patterns():
                if length is None and pattern.width != profile.compact_bits:
                    raise LoadError(f"{form.path}: compact encoding {pattern.text} is not {profile.compact_bits} bits")
                for letter, field in form.fields.labelled():
                    field.check_field_width(letter, pattern.run(letter).width, form.path)


EA = EaKind("ea", "ea/ea.yaml", EaProfile)
