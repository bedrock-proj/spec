"""Loading a unit's EA profile: ea/ea.yaml declares it, ea/forms/ is the collection of its forms."""

from __future__ import annotations

from typing import Any

from bedrock.ea.form import CompactForm, EaForm, EscapeForm, ExtendedForm
from bedrock.ea.profile import EaProfile
from bedrock.errors import LoadError
from bedrock.key.name import Name
from bedrock.key.pattern import Pattern
from bedrock.loader.array import expand_member
from bedrock.loader.context import LoadContext
from bedrock.loader.kind import Kind
from bedrock.loader.listing import read_listing
from bedrock.unit import Unit


def _form(context: LoadContext, unit: Unit, data: Any, relative: str) -> EaForm:
    kind = data.get("kind") if isinstance(data, dict) else None
    if kind not in unit.ea_form_kinds:
        raise LoadError(f"{relative}: an EA form of {unit.name} has kind {', '.join(unit.ea_form_kinds)}, not {kind!r}")
    return context.validate(unit.ea_form_kinds[kind], data, relative)


class EaKind(Kind[Unit]):
    slot = "ea"

    def load(self, context: LoadContext, unit: Unit) -> EaProfile | None:
        declaration = f"{unit.root}/ea/ea.yaml"
        if not context.exists(declaration):
            return None
        profile = context.validate(EaProfile, context.read(declaration), declaration)
        context.registry.add(profile, f"{unit.path}/ea")
        listing = f"{unit.root}/ea/forms/form.yaml"
        if not context.exists(listing):
            raise LoadError(f"{declaration}: {listing} for the forms of {profile.name} does not exist")
        for element in read_listing(context.read(listing), listing):
            relative = f"{unit.root}/ea/forms/{element}/form.yaml"
            if not context.exists(relative):
                raise LoadError(f"{listing}: {relative} for member {element} does not exist")
            for data in expand_member(context.read(relative), relative):
                form = _form(context, unit, data, relative)
                context.registry.add(form, f"{profile.path}/forms/{form.name}")
                profile._forms.append(form)
        return profile

    def check(self, context: LoadContext, unit: Unit, profile: EaProfile) -> None:
        context.spaces["EaProfile"].add(Name(profile.name), profile.path)
        descriptor_bytes = {
            variant.descriptor_bytes
            for form in profile.forms
            if isinstance(form, EscapeForm)
            for variant in form.variants
        }
        for form in profile.forms:
            context.spaces[f"EaForm[{profile.path}]"].add(Name(form.name), form.path)
            if isinstance(form, ExtendedForm) and form.encoding.width // 8 not in descriptor_bytes:
                raise LoadError(
                    f"{form.path}: no EXT encoding of {profile.path} is followed by "
                    f"{form.encoding.width // 8} descriptor bytes"
                )
            for pattern in form.patterns():
                for letter, field in form.fields.labelled():
                    width = pattern.run(letter).width
                    for register in field.group.get().members:
                        if register.encoding is not None and register.encoding >= 1 << width:
                            raise LoadError(
                                f"{form.path}: field {letter} is {width} bits; "
                                f"{register.name} encodes as {register.encoding}"
                            )
                if isinstance(form, CompactForm):
                    space = f"EaCompact[{profile.path}]"
                elif isinstance(form, ExtendedForm):
                    space = f"EaDescriptor[{profile.path}]"
                else:
                    continue
                context.spaces[space].add(Pattern(pattern), f"{form.path} {pattern.text}")


KIND = EaKind()
